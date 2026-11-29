import { Media } from './Media';
import { EpisodeInfo } from './SeasonPresentation';
import { SpecialWatch } from './EpisodeDetailOwner';
import { HistoryEpisode } from './HistoryOwner';
export interface SpecialDecision { media:Media; id:number; number:number; title:string; watched:boolean; at:number; }
export interface SpecialSnapshot { scope:string; revision:number; count:number; }
export function validSpecialDecision(r:SpecialDecision):boolean{
 return !!r&&!!r.media&&r.media.kind==='show'&&/^show:[1-9][0-9]*$/.test(r.media.id)&&typeof r.media.title==='string'&&Number.isFinite(r.media.year)&&typeof r.media.watched==='boolean'&&Number.isSafeInteger(r.id)&&r.id>0&&Number.isSafeInteger(r.number)&&r.number>0&&typeof r.title==='string'&&typeof r.watched==='boolean'&&Number.isSafeInteger(r.at)&&(r.watched?r.at>0:r.at===0);
}
export function specialDecision(media:Media,ep:EpisodeInfo,watched:boolean,at:number,now:number):SpecialDecision|undefined{
 const air=Date.parse(ep.firstAired);
 if(ep.season!==0||!Number.isFinite(air)||air>now||!Number.isSafeInteger(at)||at<=0||at>now){return undefined;}
 const r:SpecialDecision={media:media,id:ep.id,number:ep.number,title:ep.title,watched:watched,at:watched?at:0};
 return validSpecialDecision(r)?r:undefined;
}
// Local decisions never enter ordinary event/receipt/queue tables. Explicit
// local tombstones suppress only the local view, not a remote play.
export class SpecialWatchOwner{
 private value:SpecialSnapshot={scope:'',revision:0,count:0};
 private rows:Map<string,Map<number,SpecialDecision>>=new Map<string,Map<number,SpecialDecision>>();
 private updates:number=0;
 snapshot():SpecialSnapshot{return this.value;}
 computations():number{return this.updates;}
 activate(scope:string):void{if(scope===this.value.scope){return;}this.rows.clear();this.value={scope:scope,revision:this.value.revision+1,count:0};}
 replace(scope:string,rows:SpecialDecision[]):boolean{
  if(!scope||scope!==this.value.scope){return false;}
  const next=new Map<string,Map<number,SpecialDecision>>();let count=0,changed=false;
  for(const row of rows){if(!validSpecialDecision(row)){throw new Error('Invalid special decision');}let group=next.get(row.media.id);if(!group){group=new Map<number,SpecialDecision>();next.set(row.media.id,group);}if(group.has(row.id)){throw new Error('Duplicate special decision');}
   const old=this.rows.get(row.media.id)?.get(row.id);const same=old&&JSON.stringify(old)===JSON.stringify(row);group.set(row.id,same?old:row);if(!same){changed=true;this.updates++;}count++;
  }
  if(changed||count!==this.value.count){this.rows=next;this.value={scope:scope,revision:this.value.revision+1,count:count};return true;}return false;
 }
 patch(scope:string,row:SpecialDecision):boolean{
  if(!scope||scope!==this.value.scope||!validSpecialDecision(row)){return false;}
  let group=this.rows.get(row.media.id);if(!group){group=new Map<number,SpecialDecision>();this.rows.set(row.media.id,group);}
  const old=group.get(row.id);if(old&&JSON.stringify(old)===JSON.stringify(row)){return false;}
  group.set(row.id,row);this.updates++;this.value={scope:scope,revision:this.value.revision+1,count:this.value.count+(old?0:1)};return true;
 }
 view(scope:string,showId:string,episodes:EpisodeInfo[],remote:Map<number,SpecialWatch>):Map<number,SpecialWatch>{
  const result=new Map<number,SpecialWatch>(remote);if(!scope||scope!==this.value.scope){return result;}
  const group=this.rows.get(showId);if(!group){return result;}
  for(const ep of episodes){const r=group.get(ep.id);if(ep.season!==0||!r||r.number!==ep.number){continue;}if(r.watched){result.set(ep.id,{id:ep.id,watchedAt:r.at,local:true});}else{result.delete(ep.id);}}
  return result;
 }
 localDecision(scope:string,showId:string,id:number,number:number):boolean{const row=this.rows.get(showId)?.get(id);return !!scope&&scope===this.value.scope&&!!row&&row.number===number;}
 history(scope:string):HistoryEpisode[]{
  const result:HistoryEpisode[]=[];if(!scope||scope!==this.value.scope){return result;}
  for(const group of this.rows.values()){for(const row of group.values()){if(row.watched){result.push({media:row.media,id:row.id,season:0,number:row.number,title:row.title,at:row.at});}}}return result;
 }
}
