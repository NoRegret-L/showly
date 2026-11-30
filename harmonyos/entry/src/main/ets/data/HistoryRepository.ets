import { EpisodeStore, EpisodeBackupState, JournalIntent } from './EpisodeStore';
import { Media } from '../model/Media';
import { RemoteLibraryObservation, RemoteShowObservation } from '../model/RemoteObservation';
import { ReadCheckpoint, ReadDecision, allowLocalScope } from '../model/EffectiveState';
import { CommonEntry } from '../model/ThreeWay';
import { TimedDecision } from '../model/ProgressRules';
import { HistorySource } from '../model/HistoryOwner';
import { HistoryReadIndex, HistoryReadInput, HistoryReadResult } from '../model/HistoryReadModel';
export interface HistoryReadSnapshot {version:number;rows:HistorySource[];incomplete:number;}
export class HistoryRepository {
  private generation:number=0;
  private index:HistoryReadIndex=new HistoryReadIndex();
  private last?:HistoryReadSnapshot;
  private lastKey:string='';
  private members:Map<string,string>=new Map<string,string>();
  private scope:string='';
  private reads:number=0;
  readTargets():number{return this.reads;}
  private lastCloud?:RemoteLibraryObservation;
  private lastStore?:EpisodeStore;
  clear():void{this.generation++;this.index.clear();this.last=undefined;this.lastKey='';this.lastCloud=undefined;this.lastStore=undefined;this.members.clear();this.scope='';this.reads=0;}
  async read(store:EpisodeStore,scope:string,members:Media[],cloud:RemoteLibraryObservation|undefined,uuid:string,current:()=>boolean):Promise<HistoryReadSnapshot>{
    const token=++this.generation;
    const revision=store.assertProjectionReadable();
    const check=():void=>{if(token!==this.generation||!current()||!store.projectionReadable(revision)){throw new Error('History inputs changed');}};
    if(!scope||scope!==(cloud?'account:'+uuid:'device')){throw new Error('History scope unavailable');}
    const bound=await store.boundAccount();check();
    const key=JSON.stringify([scope,bound]);
    const full=!this.last||this.scope!==scope||this.lastKey!==key||this.lastCloud!==cloud||this.lastStore!==store||store.historyGlobalChanged();
    const nextMembers=new Map<string,string>();
    const ids=new Set<string>();
    const removed:string[]=[];
    for(const media of members){
      const signature=JSON.stringify(media);
      nextMembers.set(media.id,signature);
      if(full||this.members.get(media.id)!==signature){ids.add(media.id);}
    }
    for(const id of this.members.keys()){if(!nextMembers.has(id)){removed.push(id);}}
    for(const id of store.historyChangedIds()){if(nextMembers.has(id)){ids.add(id);}}
    if(!full&&!ids.size&&!removed.length&&this.last){
      store.acknowledgeHistory(revision);return this.last;
    }
    const localAllowed=allowLocalScope(!!cloud,bound,uuid);
    const local=localAllowed?await store.projectionReadInputs(bound,ids):undefined;check();
    const schedules=await store.projectionReadCatalogs(ids,true);check();
    const episodeIds=new Set<number>((local?.intents??[]).map((r:JournalIntent)=>r.episodeId));
    const checkpoints=cloud&&localAllowed?await store.projectionCheckpoints(uuid,episodeIds):new Map<number,ReadCheckpoint>();check();
    const common=cloud&&localAllowed?await store.projectionCommonStates(uuid,episodeIds):new Map<string,CommonEntry>();check();
    const byId=new Map<string,EpisodeBackupState>();
    for(const state of local?.states??[]){byId.set(state.catalog.showId,state);}
    const remote=new Map<string,RemoteShowObservation>();
    for(const show of cloud?.shows??[]){if(ids.has(show.id)){remote.set(show.id,show);}}
    const intents=new Map<string,JournalIntent[]>();
    for(const intent of local?.intents??[]){
      let list=intents.get(intent.showId);
      if(!list){list=[];intents.set(intent.showId,list);}
      list.push(intent);
    }
    const inputs:HistoryReadInput[]=[];
    for(const media of members){
      if(!ids.has(media.id)){continue;}
      const state=byId.get(media.id);
      const decisions:ReadDecision[]=[];
      const timed:TimedDecision[]=[];
      const cp:ReadCheckpoint[]=[];
      const base:CommonEntry[]=[];
      for(const intent of intents.get(media.id)??[]){
        decisions.push({episodeId:intent.episodeId,seq:intent.seq,watched:intent.watched});
        timed.push({episodeId:intent.episodeId,seq:intent.seq,watched:intent.watched,changedAt:intent.changedAt});
        const checkpoint=checkpoints.get(intent.episodeId);
        const entry=common.get(intent.episodeId.toString());
        if(checkpoint){cp.push(checkpoint);}if(entry){base.push(entry);}
      }
      inputs.push({media:media,full:schedules.get(media.id),localEpisodes:state?.catalog.episodes??[],localIds:state?.watchedIds??[],remote:remote.get(media.id),cloudActive:!!cloud,decisions:decisions,timed:timed,checkpoints:cp,common:base});
    }
    if(await store.boundAccount()!==bound){throw new Error('History binding changed');}check();
    const results=full?this.index.update(scope,inputs):this.index.patch(scope,inputs,removed);
    this.reads+=ids.size;
    const snapshot:HistoryReadSnapshot={version:this.index.version(),rows:results.map((r:HistoryReadResult)=>r.row),incomplete:results.filter((r:HistoryReadResult)=>r.incomplete).length};
    this.last=snapshot;this.lastKey=key;this.lastCloud=cloud;this.lastStore=store;this.scope=scope;this.members=nextMembers;
    store.acknowledgeHistory(revision);
    return snapshot;
  }
}
