import { PageStateOwner, PageSummary, samePageSummary } from './PageStateOwner';
import { ProgressEntry, ProgressRow } from './ProgressRules';
import { PersonalLibraryRow } from './PersonalLibrary';
import { CollectionGroup } from './NavigationModel';
import { CollectionCandidate } from './CollectionRules';
import { MovieProgressSource } from './MovieProgressRules';
import { CollectionViewOwner, CollectionRecoveryOwner, CollectionUiSnapshot, emptyCollectionUi, collectionUiNext } from './CollectionViewOwner';
import { ProgressCandidateIndex } from './ProgressCandidates';
import { ProgressTitleOrder } from './ProgressTitleOrder';
import { RevisionMemo } from './ReadModelCache';
import { StableDisplayOrder } from './StableDisplayOrder';

function emptySummary():PageSummary{return {key:'',total:0,page:1,pages:1};}
export interface ProgressPageSnapshot {
  revision:number;show:PageSummary;movie:PageSummary;status:string;optionStatus:string;
}
// Existing independent work lanes remain registered in PageWorkSet. This owner
// groups their derived state; no database or synchronization authority.
export class ProgressPageOwner {
  readonly showRows:PageStateOwner<ProgressEntry,ProgressRow[]>=new PageStateOwner<ProgressEntry,ProgressRow[]>((entry:ProgressEntry)=>entry.row?[entry.row.media.id]:[]);
  readonly movieRows:PageStateOwner<PersonalLibraryRow,PersonalLibraryRow[]>=new PageStateOwner<PersonalLibraryRow,PersonalLibraryRow[]>((row:PersonalLibraryRow)=>[row.media.id]);
  readonly candidates:ProgressCandidateIndex=new ProgressCandidateIndex();
  readonly candidateMemo:RevisionMemo<ProgressRow[]>=new RevisionMemo<ProgressRow[]>();
  readonly showOrder:ProgressTitleOrder=new ProgressTitleOrder();
  readonly showAllOrder:ProgressTitleOrder=new ProgressTitleOrder();
  readonly movieOrder:StableDisplayOrder<MovieProgressSource>=new StableDisplayOrder<MovieProgressSource>((row:MovieProgressSource)=>row.row);
  readonly movieAllOrder:StableDisplayOrder<MovieProgressSource>=new StableDisplayOrder<MovieProgressSource>((row:MovieProgressSource)=>row.row);
  private ui:ProgressPageSnapshot={revision:0,show:emptySummary(),movie:emptySummary(),status:'',optionStatus:''};
  snapshot():ProgressPageSnapshot{return this.ui;}
  private replace(show:PageSummary,movie:PageSummary,status:string,optionStatus:string):void{
    const old=this.ui;
    if(samePageSummary(old.show,show)&&samePageSummary(old.movie,movie)&&old.status===status&&old.optionStatus===optionStatus){return;}
    this.ui={revision:old.revision+1,show:show,movie:movie,status:status,optionStatus:optionStatus};
  }
  status(value:string):void{const x=this.ui;this.replace(x.show,x.movie,value,x.optionStatus);}
  optionStatus(value:string):void{const x=this.ui;this.replace(x.show,x.movie,x.status,value);}
  summary(kind:string,value:PageSummary):void{
    const x=this.ui;const next:PageSummary={key:value.key,total:value.total,page:value.page,pages:value.pages};
    if(kind==='show'){this.replace(next,x.movie,x.status,x.optionStatus);}
    else if(kind==='movie'){this.replace(x.show,next,x.status,x.optionStatus);}
  }
  resetUi():void{this.replace(emptySummary(),emptySummary(),'','');}
}
export interface CollectionPageSnapshot extends CollectionUiSnapshot {summary:PageSummary;}
export class CollectionPageOwner {
  readonly rows:PageStateOwner<CollectionGroup,PersonalLibraryRow[]>=new PageStateOwner<CollectionGroup,PersonalLibraryRow[]>((group:CollectionGroup)=>group.rows.map((row:PersonalLibraryRow)=>row.media.id));
  readonly order:StableDisplayOrder<CollectionCandidate>=new StableDisplayOrder<CollectionCandidate>((row:CollectionCandidate)=>row.row);
  readonly recovery:CollectionRecoveryOwner=new CollectionRecoveryOwner();
  readonly view:CollectionViewOwner=new CollectionViewOwner();
  private ui:CollectionPageSnapshot={revision:0,recent:[],other:false,error:'',retrying:false,summary:emptySummary()};
  snapshot():CollectionPageSnapshot{return this.ui;}
  private replace(header:CollectionUiSnapshot,summary:PageSummary):void{
    const old=this.ui;
    if(header.recent===old.recent&&header.other===old.other&&header.error===old.error&&header.retrying===old.retrying&&samePageSummary(old.summary,summary)){return;}
    this.ui={revision:old.revision+1,recent:header.recent,other:header.other,error:header.error,retrying:header.retrying,summary:summary};
  }
  publish(recent:PersonalLibraryRow[],other:boolean,error:string,retrying:boolean):void{
    this.replace(collectionUiNext(this.ui,recent,other,error,retrying),this.ui.summary);
  }
  summary(value:PageSummary):void{
    const next:PageSummary={key:value.key,total:value.total,page:value.page,pages:value.pages};this.replace(this.ui,next);
  }
  clearUi():void{
    if(!this.ui.recent.length&&!this.ui.other&&!this.ui.error&&!this.ui.retrying&&samePageSummary(this.ui.summary,emptySummary())){return;}
    this.replace(emptyCollectionUi(),emptySummary());
  }
  releaseDerived():void{this.order.clear();this.recovery.clear();this.clearUi();}
}
