@IsTest
private class ToPdfCanaryServiceTest {

    // Blob.toPdf() behaviour inside test context is not guaranteed, so these tests accept
    // either a PDF or a captured error. They exist for deploy coverage, not for PDF checks;
    // the real checks run from scripts/topdfcanary against the org.

    @IsTest
    static void rendersLiteralHtml() {
        ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody(
            '{"html":"<html><body><p>Hello {{ORG_URL}}</p></body></html>"}');
        assertResult(r);
    }

    @IsTest
    static void rendersEveryGenerator() {
        for (String name : ToPdfCanaryGenerators.names()) {
            String html = ToPdfCanaryGenerators.generate(name, new Map<String, Object>{
                'rows' => 3, 'pages' => 2, 'paragraphs' => 2, 'depth' => 3, 'count' => 2,
                'length' => 10, 'start' => 0, 'end' => 70, 'text' => 'plain',
                'chars' => 3000
            });
            Assert.isNotNull(html, name);
        }
        ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody(
            '{"generator":"LargeTable","params":{"rows":2,"cols":2}}');
        assertResult(r);
    }

    @IsTest
    static void rendersSameTransactionFile() {
        String png = EncodingUtil.base64Encode(Blob.valueOf('not really a png'));
        ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody(
            '{"html":"<html><body><img src=\'{{TXFILE:t.png}}\'/></body></html>","txFiles":{"t.png":"' + png + '"}}');
        assertResult(r);
        Assert.areEqual(0, [SELECT COUNT() FROM ContentVersion WHERE Title = 'topdfcanary-tmp-tx-t.png'],
            'temporary file is deleted after the render');
    }

    @IsTest
    static void rendersThroughEveryShim() {
        Map<String, Decimal> shims = ToPdfCanaryService.shims();
        for (String name : shims.keySet()) {
            String ver = String.valueOf(shims.get(name).intValue()) + '.0';
            ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody(
                '{"apiVersion":"' + ver + '","html":"<html><body><p>x</p></body></html>"}');
            assertResult(r);
            Assert.areEqual(ver, r.meta.get('apiVersion'));
        }
        ToPdfCanaryService.Result missing = ToPdfCanaryService.renderBody('{"apiVersion":"1.0","html":"<p>x</p>"}');
        Assert.isFalse(missing.ok);
        Assert.areEqual('ToPdfCanaryService.ShimException', missing.meta.get('errorType'));
    }

    @IsTest
    static void capturesErrors() {
        ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody('{"generator":"NoSuchGenerator"}');
        Assert.isFalse(r.ok);
        Assert.areEqual('ToPdfCanaryGenerators.GeneratorException', r.meta.get('errorType'));
    }

    @IsTest
    static void restEndpoints() {
        System.runAs(runner()) {
            call('POST', '/render', '{"html":"<p>x</p>"}');
            Assert.isTrue(new Set<Integer>{ 200, 422 }.contains(RestContext.response.statusCode),
                'a PDF, or a captured Blob.toPdf() error in test context');

            call('POST', '/render', '{"generator":"Nope"}');
            Assert.areEqual(422, RestContext.response.statusCode);
            Assert.isTrue(RestContext.response.responseBody.toString().contains('GeneratorException'));

            call('POST', '/render', '{not json');
            Assert.areEqual(422, RestContext.response.statusCode);

            call('POST', '/job/707000000000001', '{}');
            Assert.areEqual(404, RestContext.response.statusCode, 'POST only renders at /render');

            call('GET', '/info', null);
            Assert.areEqual(200, RestContext.response.statusCode);
            Map<String, Object> info = (Map<String, Object>) JSON.deserializeUntyped(
                RestContext.response.responseBody.toString());
            Assert.isTrue(info.containsKey('serviceApiVersion') && info.containsKey('shims'));
            Assert.isFalse(info.containsKey('orgId'), 'the org id is not published');

            call('GET', '/elsewhere', null);
            Assert.areEqual(404, RestContext.response.statusCode);
        }
    }

    @IsTest
    static void refusesCallersWithoutThePermission() {
        System.runAs(newUser()) {
            call('POST', '/render', '{"html":"<p>x</p>"}');
            Assert.areEqual(403, RestContext.response.statusCode);
            call('GET', '/info', null);
            Assert.areEqual(403, RestContext.response.statusCode);
        }
    }

    @IsTest
    static void generatorsRejectOutOfRangeInput() {
        for (Map<String, Object> params : new List<Map<String, Object>>{
                new Map<String, Object>{ 'rows' => 100000000 },
                new Map<String, Object>{ 'rows' => -1 } }) {
            try {
                ToPdfCanaryGenerators.generate('LargeTable', params);
                Assert.fail('expected a GeneratorException for ' + params);
            } catch (ToPdfCanaryGenerators.GeneratorException e) {
                Assert.isTrue(e.getMessage().contains('rows'));
            }
        }
        for (Map<String, Object> params : new List<Map<String, Object>>{
                new Map<String, Object>{ 'tag' => 'div onload="x"' },
                new Map<String, Object>{ 'tag' => '' } }) {
            try {
                ToPdfCanaryGenerators.generate('DeepNesting', params);
                Assert.fail('expected a GeneratorException for ' + params);
            } catch (ToPdfCanaryGenerators.GeneratorException e) {
                Assert.isTrue(e.getMessage().contains('tag'));
            }
        }
        try {
            ToPdfCanaryGenerators.generate('CharacterSweep', new Map<String, Object>{ 'per_row' => 0 });
            Assert.fail('per_row 0 would loop forever');
        } catch (ToPdfCanaryGenerators.GeneratorException e) {
            Assert.isTrue(e.getMessage().contains('per_row'));
        }
        try {
            ToPdfCanaryGenerators.generate('CharacterSweep', new Map<String, Object>{ 'perRow' => 8 });
            Assert.fail('old or misspelled parameter names are rejected');
        } catch (ToPdfCanaryGenerators.GeneratorException e) {
            Assert.isTrue(e.getMessage().contains('perRow'));
        }
        String html = ToPdfCanaryGenerators.generate('ManyImages',
            new Map<String, Object>{ 'count' => 1, 'file' => 'a"b.png' });
        Assert.isTrue(html.contains('a&quot;b.png'), 'file names are escaped');
    }

    @IsTest
    static void badRequestsAreCaptured() {
        ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody('{not json');
        Assert.isFalse(r.ok);
        Assert.isNotNull(r.meta.get('errorType'));

        r = ToPdfCanaryService.renderBody('{"generator":"LargeTable","params":[1,2]}');
        Assert.isFalse(r.ok, 'params must be an object');

        String png = EncodingUtil.base64Encode(Blob.valueOf('x'));
        r = ToPdfCanaryService.renderBody('{"apiVersion":"1.0","html":"<p>x</p>","txFiles":{"t.png":"' + png + '"}}');
        Assert.isFalse(r.ok);
        Assert.areEqual(0, [SELECT COUNT() FROM ContentVersion WHERE Title LIKE 'topdfcanary-tmp-%'],
            'no temporary file is saved when the request fails before rendering');
    }

    @IsTest
    static void asyncRenderSavesFile() {
        System.runAs(runner()) {
            asyncRender();
        }
    }

    private static void asyncRender() {
        Test.startTest();
        call('POST', '/render', '{"async":true,"html":"<html><body><p>x</p></body></html>"}');
        Test.stopTest();
        Assert.areEqual(202, RestContext.response.statusCode);
        Map<String, Object> reply = (Map<String, Object>) JSON.deserializeUntyped(
            RestContext.response.responseBody.toString());
        String jobId = (String) reply.get('jobId');

        Map<String, Object> st = ToPdfCanaryService.jobStatus(jobId);
        Assert.areEqual('Completed', st.get('status'));
        Assert.isNotNull(st.get('contentVersionId'), 'the PDF or the error JSON is saved either way');
        Assert.isNotNull(st.get('meta'));

        call('GET', '/job/' + jobId, null);
        Assert.isTrue(RestContext.response.responseBody.toString().contains('contentVersionId'));

        Assert.areEqual('NotFound', ToPdfCanaryService.jobStatus('not an id').get('status'));
    }

    @IsTest
    static void tokens() {
        Assert.isNull(ToPdfCanaryService.substituteTokens(null));
        String out = ToPdfCanaryService.substituteTokens('{{ASSETS}}|{{ORG_URL}}|{{BIGIMG}}');
        Assert.isTrue(out.contains('/resource/ToPdfCanaryAssets|'));
        Assert.isTrue(out.endsWith('/resource/ToPdfCanaryBigImage'));
    }

    /** Sets up RestContext for a call to /services/apexrest/toPdfCanary/v1<path> and makes it. */
    private static void call(String method, String path, String body) {
        RestContext.request = new RestRequest();
        RestContext.request.httpMethod = method;
        RestContext.request.requestURI = '/services/apexrest/toPdfCanary/v1' + path;
        RestContext.request.requestBody = body == null ? null : Blob.valueOf(body);
        RestContext.response = new RestResponse();
        if (method == 'POST') {
            ToPdfCanaryService.render();
        } else {
            ToPdfCanaryService.info();
        }
    }

    /** A user with the ToPdfCanary_Runner permission set, as the runner logs in. */
    private static User runner() {
        User u = newUser();
        PermissionSet ps = [SELECT Id FROM PermissionSet WHERE Name = 'ToPdfCanary_Runner' LIMIT 1];
        System.runAs(new User(Id = UserInfo.getUserId())) {
            insert new PermissionSetAssignment(AssigneeId = u.Id, PermissionSetId = ps.Id);
        }
        return u;
    }

    private static User newUser() {
        String unique = 'topdfcanary' + String.valueOf(Math.abs(Crypto.getRandomInteger())) + '@example.com.invalid';
        User u = new User(Alias = 'pdfst', Email = unique, Username = unique, LastName = 'ToPdfCanary',
            ProfileId = UserInfo.getProfileId(), TimeZoneSidKey = 'GMT', LocaleSidKey = 'en_US',
            EmailEncodingKey = 'UTF-8', LanguageLocaleKey = 'en_US');
        System.runAs(new User(Id = UserInfo.getUserId())) {
            insert u;
        }
        return u;
    }

    private static void assertResult(ToPdfCanaryService.Result r) {
        Assert.isNotNull(r.meta.get('totalMs'));
        if (r.ok) {
            Assert.isNotNull(r.pdf);
        } else {
            Assert.isNotNull(r.meta.get('errorMessage'));
        }
    }
}
