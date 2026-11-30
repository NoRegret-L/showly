#!/usr/bin/env python3
"""Build121: execute the real history repository against a fenced host read adapter."""
from pathlib import Path
import shutil, subprocess, tempfile
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    (work/"model").mkdir(); (work/"data").mkdir()
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/"model"/(path.stem+".ts"))
    shutil.copyfile(root/"data/HistoryRepository.ets",work/"data/HistoryRepository.ts")
    # Host adapter exercises real repository admission, scoped requests, and
    # invalidation. Native SQL/ArkUI still require their own build/device tests.
    (work/"data/EpisodeStore.ts").write_text("""
import { CommitFence } from '../model/CommitFence';
import { FullEpisodeCatalog } from '../model/ShowCatalog';
import { ReadCheckpoint } from '../model/EffectiveState';
import { CommonEntry } from '../model/ThreeWay';
export interface EpisodeBackupState {catalog:{showId:string;episodes:{id:number;season:number;number:number;title:string}[]};watchedIds:number[]}
export interface JournalIntent {showId:string;episodeId:number;seq:number;watched:boolean;changedAt:number}
export class EpisodeStore {
  fence=new CommitFence();bound='';states=new Map<string,EpisodeBackupState>();intents=new Map<string,JournalIntent>();queries:number[]=[];
  assertProjectionReadable(){return this.fence.assertReadable()}
  projectionReadable(rev:number){return this.fence.readable(rev)}
  historyGlobalChanged(){return this.fence.historyGlobalChanged()}
  historyChangedIds(){return this.fence.historyChangedIds()}
  acknowledgeHistory(rev:number){this.fence.acknowledgeHistory(rev)}
  async boundAccount(){return this.bound}
  async projectionReadInputs(bound:string,ids:Set<string>){
    if(bound!==this.bound)throw Error('bound');
    this.queries.push(ids.size);
    const states:EpisodeBackupState[]=[],intents:JournalIntent[]=[];
    for(const id of ids){const s=this.states.get(id),i=this.intents.get(id);if(s)states.push(s);if(i)intents.push(i)}
    return {states,intents}
  }
  async projectionReadCatalogs(ids:Set<string>,retain:boolean){return new Map<string,FullEpisodeCatalog>()}
  async projectionCheckpoints(uuid:string,ids:Set<number>){return new Map<number,ReadCheckpoint>()}
  async projectionCommonStates(uuid:string,ids:Set<number>){return new Map<string,CommonEntry>()}
}
""",encoding="utf-8")
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","data/HistoryRepository.ts","model/HistoryOwner.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const a=require('node:assert/strict');
const {HistoryRepository}=require('./data/HistoryRepository');
const {EpisodeStore}=require('./data/EpisodeStore');
const {HistoryOwner,historyRange}=require('./model/HistoryOwner');
const {readHistorySource}=require('./model/HistoryReadModel');
const now=Date.parse('2026-11-01T09:00:00Z');
const media=id=>({id:'show:'+id,kind:'show',title:'Title '+id,year:2025,watched:false});
const ep=id=>({id,season:1,number:1,title:'Episode '+id});
const input=(id,at)=>({media:media(id),localEpisodes:[ep(id)],localIds:[id],cloudActive:false,decisions:[{episodeId:id,seq:1,watched:true}],timed:[{episodeId:id,seq:1,watched:true,changedAt:at}],checkpoints:[],common:[]});
const base=input(1,now-1000);
const remote={id:'show:1',title:'Title 1',watchedEpisodes:2,updatedAt:'',positions:[{season:1,number:1,plays:1,lastWatchedAt:new Date(now-1000).toISOString()},{season:9,number:1,plays:1,lastWatchedAt:new Date(now-500).toISOString()}]};
const partial=readHistorySource({...base,remote,cloudActive:true,decisions:[],timed:[]});
a(partial.incomplete);a.equal(partial.row.source.episodes.length,1);a.equal(partial.row.source.episodes[0].watchedAt,now-1000);
const undated=readHistorySource({...base,remote:{...remote,positions:remote.positions.map(p=>({...p,lastWatchedAt:''}))},cloudActive:true,decisions:[],timed:[]});
a(undated.incomplete);a.equal(undated.row.source.episodes[0].watchedAt,0);
const local=readHistorySource({...base,remote,cloudActive:true,decisions:[{episodeId:1,seq:1,watched:false}],timed:[]});
a(local.incomplete);a.equal(local.row.source.episodes.length,0);
(async()=>{
for(const n of [393,10000]){
 const store=new EpisodeStore(),repo=new HistoryRepository(),owner=new HistoryOwner(),members=Array.from({length:n},(_,i)=>media(i+1));
 const times=new Map();
 const write=(id,at,seq)=>{
   const key='show:'+id;store.states.set(key,{catalog:{showId:key,episodes:[ep(id)]},watchedIds:[id]});
   store.intents.set(key,{showId:key,episodeId:id,seq,watched:true,changedAt:at});times.set(id,at);
 };
 for(let i=1;i<=n;i++)write(i,now-i*86400000,1);
 let snap=await repo.read(store,'device',members,undefined,'',()=>true);
 a.equal(repo.readTargets(),n);owner.update('device',snap.rows);
 const startSort=owner.sortCount();
 a.strictEqual(await repo.read(store,'device',members,undefined,'',()=>true),snap);
 owner.update('device',snap.rows);a.equal(owner.sortCount(),startSort);
 for(let i=0;i<200;i++){
  const id=i%n+1,unchanged=snap.rows.find(r=>r.media.id==='show:'+((id%n)+1));
  const token=store.fence.begin();write(id,now-i-1000,i+2);store.fence.finish(token,true,['show:'+id]);
  // Another consumer acknowledges the same write; history must still see it.
  store.fence.clearChanges();store.fence.acknowledgeLibrary(store.fence.revision());
  snap=await repo.read(store,'device',members,undefined,'',()=>true);
  a.equal(store.queries.at(-1),1);a.equal(repo.readTargets(),n+i+1);
  a.strictEqual(snap.rows.find(r=>r.media.id===unchanged.media.id),unchanged);
  owner.update('device',snap.rows);
  const before=owner.sortCount();
  const all=owner.rows('all','',now,r=>r.media.title,r=>r.title);
  const range=historyRange('30',now);
  const expected=all.filter(r=>r.episode&&r.episode.at>=range.start&&r.episode.at<=range.end).map(r=>r.key);
  a.deepEqual(owner.rows('30','',now,r=>r.media.title,r=>r.title).filter(r=>r.episode).map(r=>r.key),expected);
  a.equal(owner.sortCount(),before);
  const expectedIds=Array.from(times.entries()).sort((x,y)=>y[1]-x[1]||x[0]-y[0]).map(x=>x[0]);
  a.deepEqual(all.filter(r=>r.episode).map(r=>r.episode.id),expectedIds);
 }
 const unrelated=store.fence.begin();store.fence.finish(unrelated,true,['show:99999999']);
 const old=snap; snap=await repo.read(store,'device',members,undefined,'',()=>true);a.strictEqual(snap,old);
 const global=store.fence.begin();store.fence.finish(global,false,[],true);
 await repo.read(store,'device',members,undefined,'',()=>true);a.equal(store.queries.at(-1),n);
 const subset=members.slice(1);snap=await repo.read(store,'device',subset,undefined,'',()=>true);a(!snap.rows.some(r=>r.media.id==='show:1'));
 repo.clear();owner.clear();a.equal(owner.rows('all','',now,r=>r.media.title,r=>r.title).length,0);
 await a.rejects(repo.read(store,'account:B',members,undefined,'B',()=>true));
}
console.log('Build121: actual repository 393/10000 x 200, one scoped target per write, independent acknowledgement, exact range/order, partial positives, unknown time, scope and full fallback passed');
})().catch(e=>{console.error(e);process.exitCode=1});
""",encoding="utf-8")
    subprocess.run(["node","test.cjs"],cwd=work,check=True)
page=(root/"pages/Index.ets").read_text()
assert "if(pressure){this.historyOwner.clear();this.historyRepository.clear();}" in page
assert "if (!this.pageVisible || this.gridPendingSlot===slot" in page
assert ".borderRadius(100)" in page and ".margin({left:28,right:28,bottom:8})" in page
print("Build121 lifecycle and upstream capsule navigation source contracts passed")
