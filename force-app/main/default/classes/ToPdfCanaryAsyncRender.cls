/**
 * Renders one case in a Queueable, for the size-limit ladder: async Apex gets 12 MB heap and
 * 60 s CPU. The result is saved as a ContentVersion titled topdfcanary-tmp-job-<jobId>: the PDF on success,
 * or a small JSON file on a caught error. Description holds the stats JSON either way.
 * An uncatchable limit error kills the job instead; ToPdfCanaryService.jobStatus reports the
 * AsyncApexJob status and ExtendedStatus for that.
 */
public with sharing class ToPdfCanaryAsyncRender implements Queueable {
    private final String body;

    public ToPdfCanaryAsyncRender(String body) {
        this.body = body;
    }

    public static String titleFor(String jobId) {
        return ToPdfCanaryService.TEMP_TITLE_PREFIX + 'job-' + jobId.left(15);
    }

    public void execute(QueueableContext ctx) {
        ToPdfCanaryService.Result r = ToPdfCanaryService.renderBody(body);
        r.meta.put('async', true);
        String meta = JSON.serialize(r.meta);
        ContentVersion cv = new ContentVersion(
            Title = titleFor(String.valueOf(ctx.getJobId())),
            PathOnClient = r.ok ? 'output.pdf' : 'error.json',
            VersionData = r.ok ? r.pdf : Blob.valueOf(meta),
            Description = meta.left(1000)
        );
        insert as user cv;
    }
}
