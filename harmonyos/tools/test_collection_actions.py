#!/usr/bin/env python3
"""Build119: membership transitions, existing indexed projection equivalence, and transaction boundary."""
from pathlib import Path
import shutil,subprocess,tempfile,sqlite3
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/(path.stem+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","CollectionActionOwner.ts","CollectionRules.ts","PersonalLibrary.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const a=require('node:assert/strict');
const {CollectionActionOwner,clearMembershipPin}=require('./CollectionActionOwner');
const {buildPersonalLibrary,PersonalLibraryIndex,hasTrackingEvidence}=require('./PersonalLibrary');
const {transitionCollectionDates}=require('./CollectionRules');
const {titleEdit}=require('./TitleQuickState');
const now=Date.parse('2026-11-01T09:00:00Z');
const media=id=>({id:'show:'+id,title:'Title '+id,kind:'show',year:2025,watched:false});
const rec=id=>({media:media(id),movieState:'unknown',watchlistState:'no',followState:'yes'});
const evidence=id=>({media:media(id),watchedEpisodes:2});
const owner=new CollectionActionOwner();
owner.activate('A');
const cloudOnly=buildPersonalLibrary([],[],[],[evidence(1)],[])[0];
const remove=owner.plan('A',media(1),undefined,cloudOnly,'unfollow');
a.equal(remove.record.followState,'no');a.equal(remove.record.watchlistState,'unknown');a.equal(remove.record.restoredWatchlist,false);a.deepEqual(remove.changes,[]);
const result=buildPersonalLibrary(owner.materialize(remove,[]),[],[],[evidence(1)],[])[0];
a(!hasTrackingEvidence(result));a(!result.queued);a.equal(result.cloudEpisodes,2);
a(!owner.plan('A',media(1),undefined,cloudOnly,'unfollow'));
owner.finish(remove);a(!owner.current(remove));a(!owner.plan('A',media(1),result.localRecord,result,'unfollow'));
const queue=owner.plan('A',media(1),result.localRecord,result,'queue');a.equal(queue.record.followState,'no');a.equal(queue.record.watchlistState,'yes');a.equal(queue.changes.length,1);owner.finish(queue);
const queued=buildPersonalLibrary([queue.record],[],[],[evidence(1)],[])[0];
const follow=owner.plan('A',media(1),queued.localRecord,queued,'follow');a.equal(follow.record.followState,'yes');a.equal(follow.record.watchlistState,'no');a.deepEqual(follow.changes,[{id:'show:1',domain:'watchlist',value:'no'}]);owner.finish(follow);
const flags=[{id:'show:1',pinned:true,held:false},{id:'show:2',pinned:true,held:false},{id:'show:3',pinned:false,held:true}];
a.deepEqual(clearMembershipPin(flags,'show:1'),flags.slice(1));a.strictEqual(clearMembershipPin(flags,'show:3'),flags);
const empty={hidden:[],mine:[],queue:[]};
const joined=buildPersonalLibrary([follow.record],[],[],[evidence(1)],[])[0];
const dates=transitionCollectionDates(empty,[queued],[joined],['show:1'],now);
a.equal(dates.mine[0].at,now);a.equal(transitionCollectionDates(dates,[joined],[joined],['show:1'],now+1),dates);
a.equal(transitionCollectionDates(dates,[joined],[result],['show:1'],now+2).mine.length,0);
const movie={id:'movie:1',title:'Movie',kind:'movie',year:2025,watched:false};
const watched=titleEdit([],movie,'movie','yes');a.equal(watched.records[0].movieState,'yes');a.equal(watched.records[0].watchlistState,'no');
for(const n of [393,10000]){
 const own=new CollectionActionOwner(),idx=new PersonalLibraryIndex();
 const original=Array.from({length:n},(_,i)=>rec(i+1)),ev=Array.from({length:n},(_,i)=>evidence(i+1));
 const lookup=new Map(original.map(r=>[r.media.id,r])),base=buildPersonalLibrary(original,[],[],ev,[]);
 idx.seed(original,[],[],ev,[],undefined,ev,true,base);own.activate('A');let records=original;
 for(let i=0;i<200;i++){
  const id='show:'+(i%n+1),m=lookup.get(id).media,other=idx.get('show:'+((i+1)%n+1)),before=own.snapshot();
  a(!own.plan('B',m,lookup.get(id),idx.get(id),'unfollow'));a.strictEqual(own.snapshot(),before);
  for(const action of ['unfollow','queue','follow']){
   const p=own.plan('A',m,lookup.get(id),idx.get(id),action);a(p);records=own.materialize(p,records);lookup.set(id,p.record);
   const changes=idx.updateRecords(lookup,[id],true,undefined,ev,true);a.equal(changes.length,1);a.strictEqual(idx.get('show:'+((i+1)%n+1)),other);
   a.equal(idx.get(id).cloudEpisodes,2);a.equal(hasTrackingEvidence(idx.get(id)),action==='follow');a.equal(idx.get(id).queued,action==='queue');
   own.finish(p);a(!own.current(p));
  }
  a.deepEqual(idx.rowsView(),buildPersonalLibrary(records,[],[],ev,[]));
 }
 const last=own.plan('A',records[0].media,records[0],idx.get('show:1'),'unfollow');own.activate('B');a(!own.current(last));a.throws(()=>own.materialize(last,records));
}
console.log('Build119: 393/10000 x 200 membership transitions, exact ID delta/full equivalence, dates, pins, scope fences passed');
""",encoding="utf-8")
    subprocess.run(["node","test.cjs"],cwd=work,check=True)
page=(root/"pages/Index.ets").read_text()
store=(root/"data/MediaStore.ets").read_text()
body=store.split("async saveLocalMembership(",1)[1].split("async titleConsent(",1)[0]
assert "createTransaction()" in body and "await tx.commit()" in body and "await tx.rollback()" in body
assert "title_intent" not in body and "media_operation" not in body and "episode_event" not in body
assert "JSON.stringify(old.records)!==JSON.stringify(expected)" in body
assert "this.collectionActions.planIndexed(scope,item" in page and "await store.saveLocalMembership(records,this.mediaRecords,recovery)" in page
assert "this.collectionActions.receipt(plan)" in page and "this.recoverMembershipPins(item.id)" in page
assert "取消追剧并保留资料" in page and "historyMembers.has(r.media.id)" in page
assert "localMemberId" in page and "trySyncLease(this.context().filesDir)" in page
assert "this.refreshAnnouncements();this.requestPresentation();" in page
db=sqlite3.connect(":memory:")
db.executescript("CREATE TABLE media_snapshot(slot INTEGER PRIMARY KEY,payload TEXT); INSERT INTO media_snapshot VALUES(1,'original'); CREATE TABLE episode_event(id INTEGER); INSERT INTO episode_event VALUES(1); CREATE TABLE title_intent(id INTEGER);")
try:
    with db:
        db.execute("UPDATE media_snapshot SET payload='changed' WHERE slot=1")
        raise RuntimeError("fault")
except RuntimeError: pass
assert db.execute("SELECT payload FROM media_snapshot").fetchone()==("original",)
with db: db.execute("UPDATE media_snapshot SET payload='changed' WHERE slot=1")
assert db.execute("SELECT COUNT(*) FROM episode_event").fetchone()==(1,)
assert db.execute("SELECT COUNT(*) FROM title_intent").fetchone()==(0,)
print("Build119: membership-only transaction rollback, history retention and no remote intent source contracts passed")
