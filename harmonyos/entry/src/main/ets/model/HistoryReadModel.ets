import { Media } from './Media';
import { FullEpisodeCatalog, ScheduledSeason, ScheduledEpisode, scheduleEpisodes } from './ShowCatalog';
import { RemoteShowObservation, RemotePlayPosition } from './RemoteObservation';
import { ReadCheckpoint, ReadDecision, resolveEpisodes } from './EffectiveState';
import { CommonEntry } from './ThreeWay';
import { TimedDecision, ProgressEpisode, progressSource } from './ProgressRules';
import { HistorySource } from './HistoryOwner';
export interface HistoryCatalogEpisode { id:number; season:number; number:number; title:string; }
export interface HistoryReadInput {
  media:Media; full?:FullEpisodeCatalog; localEpisodes:HistoryCatalogEpisode[];
  localIds:number[]; remote?:RemoteShowObservation; cloudActive:boolean;
  decisions:ReadDecision[]; timed:TimedDecision[]; checkpoints:ReadCheckpoint[]; common:CommonEntry[];
}
export interface HistoryReadResult { row:HistorySource; incomplete:boolean; }
export function historyCatalog(media:Media, episodes:HistoryCatalogEpisode[]):FullEpisodeCatalog {
  const seasons=new Map<number,ScheduledSeason>();
  for(const ep of episodes){
    if(ep.season<=0){continue;}
    let season=seasons.get(ep.season);
    if(!season){season={number:ep.season,firstAired:'',episodes:[]};seasons.set(ep.season,season);}
    const row:ScheduledEpisode={id:ep.id,season:ep.season,number:ep.number,title:ep.title,firstAired:''};
    season.episodes.push(row);
  }
  return {media:media,status:'',fetchedAt:1,seasons:Array.from(seasons.values())};
}
export function readHistorySource(input:HistoryReadInput):HistoryReadResult {
  const full=input.full??historyCatalog(input.media,input.localEpisodes);
  const checkpoints=new Map<number,ReadCheckpoint>();
  const common=new Map<string,CommonEntry>();
  for(const cp of input.checkpoints){checkpoints.set(cp.id,cp);}
  for(const entry of input.common){common.set(entry.id,entry);}
  // A missing remote position cannot establish a negative fact about other rows.
  // Retain matched remote positives and explicit unacknowledged local positives.
  const positions=new Set<string>(scheduleEpisodes(full).map((e:ScheduledEpisode)=>e.season+':'+e.number));
  const matched=(input.remote?.positions??[]).filter((r:RemotePlayPosition)=>r.season===0||positions.has(r.season+':'+r.number));
  const partial=!!input.remote&&matched.length!==input.remote.positions.length;
  let remote=input.remote;
  let decisions=input.decisions;
  if(partial&&remote){
    const positive=new Set<string>(matched.map((r:RemotePlayPosition)=>r.season+':'+r.number));
    const knownPositive=new Set<number>(scheduleEpisodes(full).filter((e:ScheduledEpisode)=>positive.has(e.season+':'+e.number)).map((e:ScheduledEpisode)=>e.id));
    decisions=decisions.filter((d:ReadDecision)=>knownPositive.has(d.episodeId)||(d.watched&&checkpoints.get(d.episodeId)?.seq!==d.seq));
    remote={id:remote.id,title:remote.title,year:remote.year,watchedEpisodes:remote.watchedEpisodes,updatedAt:remote.updatedAt,positions:matched};
  }
  const effective=resolveEpisodes(full,remote,input.cloudActive,input.localIds,decisions,checkpoints,common);
  const source=progressSource(full,effective.ids,remote,input.timed,checkpoints,input.cloudActive);
  source.media=input.media;
  const known=new Set<number>(source.episodes.map((e:ProgressEpisode)=>e.episode.id));
  const dated=new Set<number>(source.episodes.filter((e:ProgressEpisode)=>e.watchedAt>0).map((e:ProgressEpisode)=>e.episode.id));
  const incomplete=partial||!effective.complete||input.localIds.some((id:number)=>!known.has(id))||input.decisions.some((d:ReadDecision)=>d.watched&&!known.has(d.episodeId))||
    effective.ids.some((id:number)=>!dated.has(id));
  source.episodes=source.episodes.filter((e:ProgressEpisode)=>e.watched);
  return {row:{media:input.media,source:source},incomplete:incomplete};
}
interface HistoryCachedRow {key:string;result:HistoryReadResult;}
export class HistoryReadIndex {
  private scope:string='';
  private rows:Map<string,HistoryCachedRow>=new Map<string,HistoryCachedRow>();
  private revision:number=0;
  private computed:number=0;
  clear():void{this.scope='';this.rows.clear();this.revision++;this.computed=0;}
  version():number{return this.revision;}
  computations():number{return this.computed;}
  // Delta admission is owned by the independent commit fence. Unknown/global
  // input changes call update() with the complete member set.
  patch(scope:string,inputs:HistoryReadInput[],removed:string[]):HistoryReadResult[]{
    if(scope!==this.scope){throw new Error('History delta scope mismatch');}
    let changed=false;
    for(const id of removed){if(this.rows.delete(id)){changed=true;}}
    for(const input of inputs){
      const id=input.media.id,key=JSON.stringify(input),old=this.rows.get(id);
      if(old&&old.key===key){continue;}
      this.rows.set(id,{key:key,result:readHistorySource(input)});this.computed++;changed=true;
    }
    if(changed){this.revision++;}
    return Array.from(this.rows.values()).map((r:HistoryCachedRow)=>r.result);
  }
  update(scope:string,inputs:HistoryReadInput[]):HistoryReadResult[]{
    if(scope!==this.scope){this.clear();this.scope=scope;}
    const next=new Map<string,HistoryCachedRow>();
    const results:HistoryReadResult[]=[];
    let changed=false;
    for(const input of inputs){
      const id=input.media.id;
      if(!scope||input.media.kind!=='show'||next.has(id)){continue;}
      const key=JSON.stringify(input);
      const previous=this.rows.get(id);
      const row:HistoryCachedRow=previous&&previous.key===key?previous:{key:key,result:readHistorySource(input)};
      if(row!==previous){this.computed++;changed=true;}
      next.set(id,row);results.push(row.result);
    }
    if(next.size!==this.rows.size||changed){this.revision++;}
    this.rows=next;
    return results;
  }
}
