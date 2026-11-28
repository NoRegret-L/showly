#!/usr/bin/env python3
from pathlib import Path
import shutil,subprocess,tempfile
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    w=Path(tmp)
    for source in (root/"model").glob("*.ets"):shutil.copyfile(source,w/(source.stem+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","SyncRunState.ts","MediaReviewScope.ts"],cwd=w,check=True)
    (w/"test.cjs").write_text("""
const a=require('node:assert/strict'),m=require('./SyncRunState');
for(let i=0;i<100;i++){
 const o=new m.ManualRunOwner();
 const start=o.begin('A','client',undefined,'import-library',100);
 a.throws(()=>o.begin('B','client',undefined,'recover',101));
 a.equal(m.validSyncRun(start,'B','client'),false);
 a.equal(m.validSyncRun(start,'A','other'),false);
 a.equal(o.transition('import-verified',101).lastImportAt,101);
 const saved=JSON.parse(JSON.stringify(o.transition('export-media',102)));
 a.equal(m.runPhaseLabel(saved.phase).includes('未完整'),true);
 o.end();
 const recovered=new m.ManualRunOwner();
 a.equal(recovered.begin('A','client',saved,'recover',103).lastImportAt,101);
 a.equal(recovered.transition('interrupted',104).lastImportAt,101);
}
const review=require('./MediaReviewScope');
for(const size of [393,10000]){
 const movies=Array.from({length:size},(_,i)=>({id:'movie:'+(i+1),kind:'movie',title:'M'+i,year:2020,watched:false}));
 const records=movies.map(media=>({media,movieState:'yes',watchlistState:'no'}));
 for(let i=0;i<100;i++){
   const id='movie:'+((i*97)%size+1);
   a.deepEqual(review.reviewedRecords(records,id),records.filter(r=>r.media.id===id));
   a.deepEqual(review.reviewedMedia(movies,id),movies.filter(r=>r.id===id));
   a.equal(review.reviewedRecords(records,id).length,1);
   a.equal(review.reviewedMedia(movies,id).length,1);
 }
 a.equal(review.reviewedRecords(records,''),records);
 a.equal(review.reviewedMedia(movies,''),movies);
 a.deepEqual(review.reviewedRecords(records,'show:1'),[]);
}
console.log('100 sync status lifecycle and identity cycles passed; 393/10k selected-domain projection equivalence passed');
""")
    subprocess.run(["node","test.cjs"],cwd=w,check=True)
page=(root/"pages/Index.ets").read_text()
run=page.split("  private async runManualSync(",1)[1].split("  private async stageOldRatings(",1)[0]
assert run.count("await buildMediaPreview(")==1
assert "await syncSelectedMedia(media,store,session,preview,selected,at,current)" in run
assert "if(result.verified){titleChecked++;}" in run
assert run.index("bound!==account.uuid")<run.index("run.begin(")
assert "releaseSyncLease(operation)" in run and "phase('interrupted')" in run
sender=(root/"data/TraktMediaSync.ets").read_text()
assert "await buildMediaPreview(binding, session, records, uuid, store, selected.id)" in sender
assert sender.index("await store.reserveOperation")<sender.index("await request.request")
assert "await readActivity(session) !== fresh.activity" in sender
assert "ManualSyncControls" in page
print("Single reviewed outer preview, verified receipt counts, persistent diagnostic status and original sender fences checked (host)")

preview=(root/"data/TraktMediaPreview.ets").read_text()
assert "reviewedMedia(snapshot.watchedMovies,targetId)" in preview
assert "reviewedMedia(snapshot.watchlist,targetId)" in preview
assert preview.index("readCloudMedia(session)")<preview.index("reviewedRecords(records,targetId)")<preview.index("await mediaStore.latestOperation")
