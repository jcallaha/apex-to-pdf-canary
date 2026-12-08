/**
 * REST endpoint that renders one stress-test case with Blob.toPdf() and returns the raw result.
 *
 * POST /services/apexrest/toPdfCanary/v1/render
 *   Body (JSON): { "html": "<html>...</html>" }                       -- render literal markup
 *            or: { "generator": "LargeTable", "params": {"rows": 500} } -- build markup in Apex (stress cases)
 *
 * Success: 200, Content-Type application/pdf, body = PDF bytes,
 *          header X-ToPdfCanary-Meta = JSON stats (sizes, CPU, heap, elapsed).
 * Failure: 422, Content-Type application/json, body = {"ok":false,"errorType":...,"errorMessage":...}.
 * Uncatchable limit errors surface as an HTTP 500 from the platform; the runner records those too.
 *
 * Access: every call needs the ToPdfCanary_Run custom permission (permission set ToPdfCanary_Runner);
 * others get 403. Unknown paths get 404. Deploy this only to an org dedicated to the suite: it renders
 * any markup it is given, and Blob.toPdf() fetches the URLs in it with the caller's access.
 *
 * Async (size-limit cases): add "async": true to the body. The render runs in a Queueable
 * (12 MB heap, 60 s CPU instead of 6 MB / 10 s) and the reply is {"ok":true,"async":true,"jobId":...}.
 *   GET /services/apexrest/toPdfCanary/v1/job/<jobId>
 *     -> {"status": AsyncApexJob.Status, "extendedStatus": ..., "contentVersionId": ..., "meta": {...}}
 *   The PDF is saved as a ContentVersion titled topdfcanary-tmp-job-<jobId>; the runner downloads it with
 *   the standard REST API (no Apex heap) and deletes it.
 *   GET /services/apexrest/toPdfCanary/v1/info -> service API version, shims and generator names.
 *
 * API versions: add "apiVersion": "67.0" to the body to call Blob.toPdf() from the shim class
 * ToPdfCanaryApi67, saved at that API version (tools/add_api_shim.py writes them). Without it the call
 * runs in this class, at its own saved version. GET info lists the shims ("shims") the org has.
 *
 * Markup tokens replaced before rendering:
 *   {{ORG_URL}}  -> the org's My Domain URL (e.g. https://acme-dev-ed.develop.my.salesforce.com)
 *   {{ASSETS}}   -> {{ORG_URL}}/resource/ToPdfCanaryAssets  (static resource with sample images)
 *   {{BIGIMG}}   -> {{ORG_URL}}/resource/ToPdfCanaryBigImage (one ~4 MB noise JPEG)
 *   {{TXFILE:name}} -> /sfc/servlet.shepherd/version/download/<id> of a ContentVersion this request
 *                   inserts from body "txFiles": {"name": "<base64>"} just before Blob.toPdf(), in the
 *                   same transaction, and deletes afterwards. Portwood found such files render blank.
 */
@RestResource(urlMapping='/toPdfCanary/v1/*')
global with sharing class ToPdfCanaryService {

    /** Custom permission a caller needs; granted by the ToPdfCanary_Runner permission set. */
    public static final String PERMISSION = 'ToPdfCanary_Run';
    /** Every file this service saves is temporary and starts with this (the runner cleans up leftovers). */
    public static final String TEMP_TITLE_PREFIX = 'topdfcanary-tmp-';

    @HttpPost
    global static void render() {
        RestRequest req = RestContext.request;
        RestResponse res = RestContext.response;
        if (!allowed(res)) {
            return;
        }
        if (!pathIs(req, '/render')) {
            notFound(res, req);
            return;
        }
        String reqBody = req.requestBody == null ? null : req.requestBody.toString();
        req.requestBody = null; // keep one copy of the request on the heap the size ladder measures

        Map<String, Object> parsed;
        Result r;
        try {
            parsed = parse(reqBody);
        } catch (Exception e) {
            r = failed(new Result(), e);
        }
        if (parsed != null && parsed.get('async') == true) {
            Id jobId = System.enqueueJob(new ToPdfCanaryAsyncRender(reqBody));
            sendJson(res, 202, new Map<String, Object>{ 'ok' => true, 'async' => true, 'jobId' => jobId });
            return;
        }
        reqBody = null;
        if (r == null) {
            r = renderRequest(parsed);
        }
        if (r.ok) {
            res.statusCode = 200;
            res.addHeader('Content-Type', 'application/pdf');
            res.addHeader('X-ToPdfCanary-Meta', JSON.serialize(r.meta));
            res.responseBody = r.pdf;
        } else {
            Map<String, Object> body = r.meta.clone();
            body.put('ok', false);
            sendJson(res, 422, body);
        }
    }

    /** GET /info: the service and shim API versions; GET /job/<id>: an async render's status. */
    @HttpGet
    global static void info() {
        RestRequest req = RestContext.request;
        RestResponse res = RestContext.response;
        if (!allowed(res)) {
            return;
        }
        String uri = req == null ? null : req.requestURI;
        if (uri != null && uri.contains('/toPdfCanary/v1/job/')) {
            sendJson(res, 200, jobStatus(uri.substringAfterLast('/')));
        } else if (pathIs(req, '/info')) {
            sendJson(res, 200, new Map<String, Object>{
                'generators' => ToPdfCanaryGenerators.names(),
                'serviceApiVersion' => classApiVersion('ToPdfCanaryService'),
                'shims' => shims()
            });
        } else {
            notFound(res, req);
        }
    }

    private static Boolean allowed(RestResponse res) {
        if (FeatureManagement.checkPermission(PERMISSION)) {
            return true;
        }
        sendJson(res, 403, new Map<String, Object>{ 'ok' => false, 'errorType' => 'Forbidden',
            'errorMessage' => 'Assign the ToPdfCanary_Runner permission set to use this service.' });
        return false;
    }

    private static Boolean pathIs(RestRequest req, String suffix) {
        String uri = req == null ? null : req.requestURI;
        return uri != null && uri.removeEnd('/').endsWith('/toPdfCanary/v1' + suffix);
    }

    private static void notFound(RestResponse res, RestRequest req) {
        sendJson(res, 404, new Map<String, Object>{ 'ok' => false, 'errorType' => 'NotFound',
            'errorMessage' => 'No such path: ' + (req == null ? null : req.requestURI) });
    }

    private static void sendJson(RestResponse res, Integer status, Object body) {
        res.statusCode = status;
        res.addHeader('Content-Type', 'application/json');
        res.responseBody = Blob.valueOf(JSON.serialize(body));
    }

    /** Blob.toPdf() called from a class saved at a particular API version (see tools/add_api_shim.py). */
    public interface Renderer {
        Blob render(String html);
    }

    public class ShimException extends Exception {}

    /** Shim class name -> its saved API version, e.g. ToPdfCanaryApi67 -> 67.0. Class metadata, so system mode. */
    public static Map<String, Decimal> shims() {
        Map<String, Decimal> out = new Map<String, Decimal>();
        for (ApexClass c : [SELECT Name, ApiVersion FROM ApexClass
                            WHERE Name LIKE 'ToPdfCanaryApi%' AND NamespacePrefix = null ORDER BY Name]) {
            out.put(c.Name, c.ApiVersion);
        }
        return out;
    }

    private static Decimal classApiVersion(String name) {
        for (ApexClass c : [SELECT ApiVersion FROM ApexClass WHERE Name = :name AND NamespacePrefix = null LIMIT 1]) {
            return c.ApiVersion;
        }
        return null;
    }

    @TestVisible
    private static Renderer rendererFor(String apiVersion) {
        if (String.isBlank(apiVersion)) {
            return null;
        }
        String name = 'ToPdfCanaryApi' + apiVersion.substringBefore('.');
        Type t = Type.forName(name);
        if (t == null) {
            throw new ShimException('No shim class ' + name + ' for API ' + apiVersion
                + ': run tools/add_api_shim.py ' + apiVersion + ' and deploy it');
        }
        return (Renderer) t.newInstance();
    }

    public class Result {
        public Boolean ok = false;
        public Blob pdf;
        public Map<String, Object> meta = new Map<String, Object>();
    }

    /** Renders a JSON request body (used by the Queueable and the tests). */
    public static Result renderBody(String body) {
        Map<String, Object> req;
        try {
            req = parse(body);
        } catch (Exception e) {
            return failed(new Result(), e);
        }
        return renderRequest(req);
    }

    private static Map<String, Object> parse(String body) {
        return String.isBlank(body) ? new Map<String, Object>() : (Map<String, Object>) JSON.deserializeUntyped(body);
    }

    private static Result failed(Result r, Exception e) {
        r.ok = false;
        r.meta.put('errorType', e.getTypeName());
        r.meta.put('errorMessage', e.getMessage());
        r.meta.put('ok', false);
        return r;
    }

    /**
     * Renders a parsed request. Values are taken out of the map as they are used, so the request is
     * not held twice while Blob.toPdf() runs: the size ladder measures heap, and copies would skew it.
     */
    public static Result renderRequest(Map<String, Object> req) {
        Result r = new Result();
        Long started = System.currentTimeMillis();
        Integer cpuStart = Limits.getCpuTime();
        try {
            String html;
            String generator = (String) req.get('generator');
            if (generator != null) {
                html = ToPdfCanaryGenerators.generate(generator, (Map<String, Object>) req.get('params'));
            } else {
                html = (String) req.remove('html');
            }
            html = substituteTokens(html);
            r.meta.put('apiVersion', req.get('apiVersion'));
            Renderer renderer = rendererFor((String) req.get('apiVersion')); // before any file is saved
            Map<String, Id> txFiles = saveTxFiles((Map<String, Object>) req.remove('txFiles'));
            for (String name : txFiles.keySet()) {
                html = html.replace('{{TXFILE:' + name + '}}',
                    '/sfc/servlet.shepherd/version/download/' + txFiles.get(name));
            }
            r.meta.put('inputLength', html == null ? null : html.length());

            r.meta.put('heapBeforeRender', Limits.getHeapSize());
            Integer cpuBeforeRender = Limits.getCpuTime();
            Long renderStart = System.currentTimeMillis();
            Blob pdf;
            try {
                pdf = renderer == null ? Blob.toPdf(html) : renderer.render(html);
            } finally {
                // An uncatchable limit error skips this; the runner deletes leftovers at the next run.
                deleteTxFiles(txFiles.values());
            }
            r.meta.put('renderMs', System.currentTimeMillis() - renderStart);
            r.meta.put('renderCpuMs', Limits.getCpuTime() - cpuBeforeRender);

            r.ok = true;
            r.pdf = pdf;
            r.meta.put('pdfSize', pdf == null ? null : pdf.size());
        } catch (Exception e) {
            failed(r, e);
        }
        r.meta.put('ok', r.ok);
        r.meta.put('totalMs', System.currentTimeMillis() - started);
        r.meta.put('cpuMs', Limits.getCpuTime() - cpuStart);
        r.meta.put('heapBytes', Limits.getHeapSize());
        return r;
    }

    /** Inserts each file as a ContentVersion in this transaction; returns name -> ContentVersion Id. */
    @TestVisible
    private static Map<String, Id> saveTxFiles(Map<String, Object> files) {
        Map<String, Id> out = new Map<String, Id>();
        if (files == null || files.isEmpty()) {
            return out;
        }
        Map<String, ContentVersion> byName = new Map<String, ContentVersion>();
        for (String name : files.keySet()) {
            byName.put(name, new ContentVersion(
                Title = TEMP_TITLE_PREFIX + 'tx-' + name,
                PathOnClient = name,
                VersionData = EncodingUtil.base64Decode((String) files.get(name)),
                Description = 'Temporary file for the Blob.toPdf stress suite (same-transaction image case)'));
        }
        insert as user byName.values();
        for (String name : byName.keySet()) {
            out.put(name, byName.get(name).Id);
        }
        return out;
    }

    private static void deleteTxFiles(List<Id> versionIds) {
        if (versionIds == null || versionIds.isEmpty()) {
            return;
        }
        List<ContentDocument> docs = new List<ContentDocument>();
        for (ContentVersion cv : [SELECT ContentDocumentId FROM ContentVersion WHERE Id IN :versionIds WITH USER_MODE]) {
            docs.add(new ContentDocument(Id = cv.ContentDocumentId));
        }
        delete as user docs;
    }

    public static Map<String, Object> jobStatus(String jobId) {
        Map<String, Object> out = new Map<String, Object>{ 'jobId' => jobId };
        if (jobId == null || !Pattern.matches('[a-zA-Z0-9]{15}|[a-zA-Z0-9]{18}', jobId)) {
            out.put('status', 'NotFound');
            return out;
        }
        List<AsyncApexJob> jobs = [SELECT Status, ExtendedStatus FROM AsyncApexJob WHERE Id = :jobId WITH USER_MODE];
        if (jobs.isEmpty()) {
            out.put('status', 'NotFound');
            return out;
        }
        out.put('status', jobs[0].Status);
        out.put('extendedStatus', jobs[0].ExtendedStatus);
        String title = ToPdfCanaryAsyncRender.titleFor(jobId);
        for (ContentVersion cv : [SELECT Id, ContentDocumentId, Description, FileExtension, ContentSize
                                  FROM ContentVersion WHERE Title = :title AND IsLatest = true WITH USER_MODE LIMIT 1]) {
            out.put('contentVersionId', cv.Id);
            out.put('contentDocumentId', cv.ContentDocumentId);
            out.put('fileExtension', cv.FileExtension);
            out.put('contentSize', cv.ContentSize);
            if (cv.Description != null) {
                try {
                    out.put('meta', JSON.deserializeUntyped(cv.Description));
                } catch (Exception e) {
                    out.put('metaRaw', cv.Description);
                }
            }
        }
        return out;
    }

    public static String substituteTokens(String html) {
        if (html == null) {
            return null;
        }
        String orgUrl = URL.getOrgDomainUrl().toExternalForm();
        return html
            .replace('{{ASSETS}}', orgUrl + '/resource/ToPdfCanaryAssets')
            .replace('{{BIGIMG}}', orgUrl + '/resource/ToPdfCanaryBigImage')
            .replace('{{ORG_URL}}', orgUrl);
    }
}
