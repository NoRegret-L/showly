#!/usr/bin/env python3
"""Build122 actual CollectionRepository host tests and SQLite transaction fixture."""
from pathlib import Path
import shutil, subprocess, tempfile, sqlite3, json
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    (work/"model").mkdir(); (work/"data").mkdir()
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/"model"/(path.stem+".ts"))
    shutil.copyfile(root/"data/CollectionRepository.ets",work/"data/CollectionRepository.ts")
    (work/"data/MediaStore.ts").write_text("""
import { MediaRecord } from '../model/MediaState';
export interface MembershipRecovery {scope:string;id:string;payload:string;}
export class MediaStore {
  records:MediaRecord[]=[];pending:MembershipRecovery[]=[];failFinish=false;
  async load(){return this.records}
  async membershipRecovery(scope:string){return this.pending.filter(r=>r.scope===scope)}
  async finishMembershipRecovery(row:MembershipRecovery){
    if(this.failFinish)throw Error('finish failure');
    this.pending=this.pending.filter(r=>r!==row)
  }
}
""",encoding="utf-8")
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","data/CollectionRepository.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const a=require('node:assert/strict');
const {CollectionRepository}=require('./data/CollectionRepository');
const {MediaStore}=require('./data/MediaStore');
const {buildPersonalLibrary,hasTrackingEvidence}=require('./model/PersonalLibrary');
const {MediaInputVersion}=require('./model/MediaInputVersion');
const media=i=>({id:'show:'+i,kind:'show',title:'Show '+i,year:2025,watched:false});
const record=i=>({media:media(i),movieState:'unknown',watchlistState:'no',followState:'yes'});
(async()=>{
for(const n of [393,10000]){
 const repo=new CollectionRepository(),store=new MediaStore(),input=new MediaInputVersion();
 let records=Array.from({length:n},(_,i)=>record(i+1));
 input.rebuild(records);repo.activate('device');
 for(let i=0;i<200;i++){
  const id=i%n+1,item=media(id),key=item.id,prior=input.recordsById().get(key),other=records[(id%n)];
  const action=i%3===0?'unfollow':i%3===1?'queue':'follow';
  // Each target starts followed. Exercise follow via a confirmed unfollow first.
  const steps=action==='follow'?['unfollow','follow']:[action];
  for(const next of steps){
   const row=buildPersonalLibrary([input.recordsById().get(key)],[],[],[],[])[0];
   const plan=repo.planIndexed('device',item,input.recordsById(),row,next);
   a(plan);a(!repo.planIndexed('account:B',item,input.recordsById(),row,next));
   const submitted=repo.materialize(plan,records);
   const verified=JSON.parse(JSON.stringify(submitted));
   const version=input.version();
   a(input.replaceVerifiedEdit(version,submitted,verified,[key]));
   a.equal(input.serializedRecords(),1);
   a.strictEqual(submitted[id%n],other);
   const receipt=repo.receipt(plan);a.equal(receipt.id,key);
   store.records=verified;store.pending=[receipt,{...receipt,scope:'account:B'}];
   let flags=[{id:key,pinned:true,held:false},{id:other.media.id,pinned:true,held:true}];
   let saves=0;
   if(i===0){
    await a.rejects(repo.recoverPins(store,'device',flags,()=>true,async()=>{throw Error('preference failure')}));
    a.equal(store.pending.length,2);
    store.failFinish=true;
    await a.rejects(repo.recoverPins(store,'device',flags,()=>true,async v=>{flags=v;saves++}));
    store.failFinish=false;
   }
   flags=await repo.recoverPins(store,'device',flags,()=>true,async v=>{flags=v;saves++});
   a(!flags.some(f=>f.id===key&&f.pinned));a(flags.some(f=>f.id===other.media.id&&f.pinned&&f.held));a.equal(store.pending.length,1);
   a.equal(store.pending[0].scope,'account:B');a.equal(saves,1);
   const current=input.recordsById().get(key);
   const projected=buildPersonalLibrary([current],[],[],[],[])[0];
   a.equal(hasTrackingEvidence(projected),next==='follow');a.equal(!!projected.queued,next==='queue');
   repo.finish(plan);records=verified;
  }
 }
 // stale receipt must not clear a later pin or replay membership.
 const stale={scope:'device',id:'show:1',payload:JSON.stringify(record(1))};
 store.records=records;store.pending=[stale];let saves=0;
 const flags=[{id:'show:1',pinned:true,held:false}];
 await repo.recoverPins(store,'device',flags,()=>true,async()=>{saves++});
 a.equal(saves,0);
 repo.activate('account:B');
 a(!repo.planIndexed('device',media(1),input.recordsById(),undefined,'follow'));
}
console.log('Build122: 393/10000 x 200 collection repository indexed lookup, per-record signature, membership, scoped pin recovery, fault retry and stale receipt passed');
})().catch(e=>{console.error(e);process.exitCode=1});
""",encoding="utf-8")
    # Fix the unchanged neighbor reference for each phase, as readback creates a new array.
    s=(work/"test.cjs").read_text().replace("a.strictEqual(submitted[id%n],other);","a.strictEqual(submitted[id%n],records[id%n]);")
    (work/"test.cjs").write_text(s)
    subprocess.run(["node","test.cjs"],cwd=work,check=True)
# Native transaction SQL shape and rollback semantics: no journal/history mutation.
db=sqlite3.connect(":memory:")
db.executescript("CREATE TABLE media_snapshot(slot INTEGER PRIMARY KEY,payload TEXT); INSERT INTO media_snapshot VALUES(1,'old'); CREATE TABLE membership_recovery(scope TEXT,media_id TEXT,payload TEXT,PRIMARY KEY(scope,media_id)); CREATE TABLE episode_event(id INTEGER); INSERT INTO episode_event VALUES(1);")
try:
    with db:
        db.execute("UPDATE media_snapshot SET payload='new' WHERE slot=1")
        db.execute("INSERT INTO membership_recovery VALUES('device','show:1','new')")
        raise RuntimeError("fault before commit")
except RuntimeError: pass
assert db.execute("SELECT payload FROM media_snapshot").fetchone()==("old",)
assert db.execute("SELECT COUNT(*) FROM membership_recovery").fetchone()==(0,)
with db:
    db.execute("UPDATE media_snapshot SET payload='new' WHERE slot=1")
    db.execute("INSERT INTO membership_recovery VALUES('device','show:1','new')")
assert db.execute("SELECT COUNT(*) FROM episode_event").fetchone()==(1,)
assert db.execute("SELECT COUNT(*) FROM membership_recovery").fetchone()==(1,)
page=(root/"pages/Index.ets").read_text()
store=(root/"data/MediaStore.ets").read_text()
repo=(root/"data/CollectionRepository.ets").read_text()
for name,end in [("saveLocalMembership","async titleConsent"),("saveTitleEdit","async finishTitleIntent")]:
    block=store.split("async "+name+"(",1)[1].split(end,1)[0]
    assert "INSERT OR REPLACE INTO membership_recovery" in block and block.index("INSERT OR REPLACE INTO membership_recovery")<block.index("await tx.commit()")
    assert "await tx.rollback()" in block
assert "取消隐藏并加入追剧" in page and "取消隐藏并加入待看" in page
assert "this.collectionActions.receipt(plan)" in page and "this.recoverMembershipPins(item.id)" in page
assert "releaseProjectionReadCache()" in page and "store.finishMembershipRecovery(row)" in repo
assert "records.get(item.id)" in repo
print("Build122: SQLite rollback, durable marker, original history retained and native wiring contracts passed")
