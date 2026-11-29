import { Media } from './Media';
import { MediaRecord, isTraktMedia, validateMediaRecords } from './MediaState';
import { PersonalLibraryRow, hasTrackingEvidence } from './PersonalLibrary';
import { TitleChange, titleEdit } from './TitleQuickState';
import { ProgressFlag } from './ProgressRules';
export interface CollectionActionPlan {scope:string;revision:number;id:string;record:MediaRecord;changes:TitleChange[];}
export interface CollectionActionSnapshot {scope:string;revision:number;id:string;busy:boolean;}
export function clearMembershipPin(flags:ProgressFlag[],id:string):ProgressFlag[]{
 if(!flags.some((f:ProgressFlag)=>f.id===id&&f.pinned)){return flags;}
 return flags.map((f:ProgressFlag):ProgressFlag=>f.id===id?{id:f.id,pinned:false,held:f.held}:f).filter((f:ProgressFlag)=>f.pinned||f.held);
}
// Explicit membership is independent of watched episodes. Reuse the existing
// per-ID library index supplied by the caller, not a second full-library cache.
export class CollectionActionOwner{
 private value:CollectionActionSnapshot={scope:'',revision:0,id:'',busy:false};
 snapshot():CollectionActionSnapshot{return this.value;}
 activate(scope:string):void{if(scope!==this.value.scope){this.value={scope:scope,revision:this.value.revision+1,id:'',busy:false};}}
 plan(scope:string,item:Media,prior:MediaRecord|undefined,row:PersonalLibraryRow|undefined,action:string):CollectionActionPlan|undefined{
  if(!scope||scope!==this.value.scope||this.value.busy||!isTraktMedia(item)||item.kind!=='show'||(prior&&prior.media.id!==item.id)||(row&&row.media.id!==item.id)){return undefined;}
  const followed=!!row&&hasTrackingEvidence(row);
  if(action==='unfollow'&&!followed||action==='follow'&&followed||action==='queue'&&!!row?.queued&&!followed||action!=='follow'&&action!=='unfollow'&&action!=='queue'){return undefined;}
  let record:MediaRecord;let changes:TitleChange[]=[];
  if(action==='unfollow'){
   // Do not manufacture a remote watchlist removal or touch episode history.
   const old:MediaRecord=prior??{media:item,movieState:'unknown',watchlistState:'unknown'};
   record={media:old.media,movieState:old.movieState,watchlistState:old.watchlistState,restoredWatchlist:old.watchlistState==='unknown'?!!row?.queued:old.restoredWatchlist,followState:'no'};
  }else{
   const edit=titleEdit(prior?[prior]:[],item,action==='follow'?'follow':'watchlist','yes');record=edit.records[0];changes=edit.changes;
  }
  validateMediaRecords([record]);
  this.value={scope:scope,revision:this.value.revision+1,id:item.id,busy:true};
  return {scope:scope,revision:this.value.revision,id:item.id,record:record,changes:changes};
 }
 current(plan:CollectionActionPlan):boolean{return this.value.busy&&this.value.scope===plan.scope&&this.value.revision===plan.revision&&this.value.id===plan.id;}
 materialize(plan:CollectionActionPlan,records:MediaRecord[]):MediaRecord[]{
  if(!this.current(plan)){throw new Error('Membership action expired');}
  let found=false;const next=records.map((r:MediaRecord):MediaRecord=>{if(r.media.id!==plan.id){return r;}found=true;return plan.record;});
  if(!found){next.push(plan.record);}return next;
 }
 finish(plan:CollectionActionPlan):void{if(this.current(plan)){this.value={scope:plan.scope,revision:plan.revision+1,id:'',busy:false};}}
}
