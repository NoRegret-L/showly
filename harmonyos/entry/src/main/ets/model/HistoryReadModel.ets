import { Media } from './Media';
import { FullEpisodeCatalog, ScheduledSeason, ScheduledEpisode } from './ShowCatalog';
import { RemoteShowObservation } from './RemoteObservation';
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
  const effective=resolveEpisodes(full,input.remote,input.cloudActive,input.localIds,input.decisions,checkpoints,common);
  if(!effective.complete){return {row:{media:input.media},incomplete:true};}
  const source=progressSource(full,effective.ids,input.remote,input.timed,checkpoints,input.cloudActive);
  source.media=input.media;
  const known=new Set<number>(source.episodes.map((e:ProgressEpisode)=>e.episode.id));
  const dated=new Set<number>(source.episodes.filter((e:ProgressEpisode)=>e.watchedAt>0).map((e:ProgressEpisode)=>e.episode.id));
  const incomplete=input.localIds.some((id:number)=>!known.has(id))||input.decisions.some((d:ReadDecision)=>d.watched&&!known.has(d.episodeId))||
    effective.ids.some((id:number)=>!dated.has(id));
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
