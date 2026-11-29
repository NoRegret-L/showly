import { DiscoverFeed } from './DiscoverRules';
import { SearchController } from './SearchController';
import { SearchGeneration } from './SearchRules';

// StateFlow-style equality-suppressed snapshots. No network, storage or
// authoritative write ownership is added here; PageWork owns read lanes.
export interface DiscoverUiSnapshot {
  revision:number; busy:boolean; status:string; total:number;
  page:number; shownPage:number; pages:number;
}
export class DiscoverPageOwner {
  private ui:DiscoverUiSnapshot={revision:0,busy:false,status:'',total:0,page:1,shownPage:1,pages:0};
  feed?:DiscoverFeed;
  feedKey:string='';
  snapshot():DiscoverUiSnapshot{return this.ui;}
  private replace(busy:boolean,status:string,total:number,page:number,shownPage:number,pages:number):void{
    const old=this.ui;
    if(old.busy===busy&&old.status===status&&old.total===total&&old.page===page&&old.shownPage===shownPage&&old.pages===pages){return;}
    this.ui={revision:old.revision+1,busy:busy,status:status,total:total,page:page,shownPage:shownPage,pages:pages};
  }
  phase(busy:boolean,status:string):void{const x=this.ui;this.replace(busy,status,x.total,x.page,x.shownPage,x.pages);}
  summary(total:number,shownPage:number,pages:number):void{const x=this.ui;this.replace(x.busy,x.status,total,x.page,shownPage,pages);}
  page(page:number):void{const x=this.ui;this.replace(x.busy,x.status,x.total,page,x.shownPage,x.pages);}
  resetUi():void{this.replace(false,'',0,1,1,0);}
  acceptFeed(key:string,feed:DiscoverFeed):boolean{
    if(this.feedKey===key&&this.feed===feed){return false;}
    this.feedKey=key;this.feed=feed;return true;
  }
  clearFeed():void{this.feed=undefined;this.feedKey='';}
}
export interface SearchUiSnapshot {
  revision:number; busy:boolean; status:string; submitted:boolean; recents:string[];
}
export class SearchPageOwner {
  readonly controller:SearchController=new SearchController();
  readonly generation:SearchGeneration=new SearchGeneration();
  readonly history:SearchGeneration=new SearchGeneration();
  private running:boolean=false;
  private ui:SearchUiSnapshot={revision:0,busy:false,status:'',submitted:false,recents:[]};
  snapshot():SearchUiSnapshot{return this.ui;}
  private replace(busy:boolean,status:string,submitted:boolean,recents:string[]):void{
    const old=this.ui;
    if(old.busy===busy&&old.status===status&&old.submitted===submitted&&old.recents===recents){return;}
    this.ui={revision:old.revision+1,busy:busy,status:status,submitted:submitted,recents:recents};
  }
  phase(busy:boolean,status:string):void{const x=this.ui;this.replace(busy,status,x.submitted,x.recents);}
  submit(busy:boolean,status:string):void{this.replace(busy,status,true,this.ui.recents);}
  recents(rows:string[]):void{
    const x=this.ui;
    if(x.recents.length===rows.length&&x.recents.every((value:string,i:number)=>value===rows[i])){return;}
    this.replace(x.busy,x.status,x.submitted,[...rows]);
  }
  resetQuery():void{this.replace(false,'',false,this.ui.recents);}
  resetUi():void{this.replace(false,'',false,this.ui.recents.length?[]:this.ui.recents);}
  beginLocal():boolean{if(this.running){return false;}this.running=true;return true;}
  finishLocal():void{this.running=false;}
}
