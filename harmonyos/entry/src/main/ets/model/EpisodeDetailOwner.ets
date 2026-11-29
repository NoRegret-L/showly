import { RemoteShowObservation, RemotePlayPosition } from './RemoteObservation';
import { EpisodeInfo } from './SeasonPresentation';
export interface EpisodeSelectionSnapshot { revision:number; id:number; scope:string; }
export function emptyEpisodeSelection():EpisodeSelectionSnapshot{return {revision:0,id:0,scope:''};}
export class EpisodeDetailOwner {
  private value:EpisodeSelectionSnapshot=emptyEpisodeSelection();
  snapshot():EpisodeSelectionSnapshot{return this.value;}
  activate(scope:string):EpisodeSelectionSnapshot{
    if(this.value.scope!==scope){this.value={scope:scope,id:0,revision:this.value.revision+1};}
    return this.value;
  }
  select(scope:string,id:number):EpisodeSelectionSnapshot{
    if(!scope||scope!==this.value.scope||!Number.isSafeInteger(id)||id<0||this.value.id===id){return this.value;}
    this.value={scope:scope,id:id,revision:this.value.revision+1};return this.value;
  }
  clear():EpisodeSelectionSnapshot{return this.activate('');}
}
export interface SpecialWatch { id:number; watchedAt:number; plays?:number; local?:boolean; }
// Positive remote observation only; never grants mutation authority.
export function specialWatches(showId:string,episodes:EpisodeInfo[],remote?:RemoteShowObservation):Map<number,SpecialWatch>{
  const result=new Map<number,SpecialWatch>();
  if(!remote||remote.id!==showId){return result;}
  const positions=new Map<number,RemotePlayPosition>();
  for(const pos of remote.positions){if(pos.season===0&&Number.isSafeInteger(pos.plays)&&pos.plays>0){positions.set(pos.number,pos);}}
  for(const ep of episodes){const pos=positions.get(ep.number);if(ep.season!==0||!pos){continue;}
    const at=Date.parse(pos.lastWatchedAt);result.set(ep.id,{id:ep.id,watchedAt:Number.isFinite(at)&&at>0?at:0,plays:pos.plays});
  }
  return result;
}
export function episodeAvailability(firstAired:string,eligible:boolean,now:number):string{
  if(eligible){return '已播';}
  const at=Date.parse(firstAired);
  return !Number.isFinite(at)?'播出日期待确认':at>now?'待播':'已播 · 尚未验证修改权限';
}
