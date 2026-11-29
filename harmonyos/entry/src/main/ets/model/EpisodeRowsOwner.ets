import { LazyRows } from './LazyRows';
export interface EpisodeDisplayRow { id:number; number:number; title:string; originalTitle?:string; watched:boolean; eligible?:boolean; firstAired?:string; rating?:number; myRating?:number; runtime?:number; overview?:string; images?:string[]; watchedAt?:number; plays?:number; localSpecial?:boolean; }
function rowKey(row:EpisodeDisplayRow):string{return JSON.stringify([row.number,row.title,row.originalTitle,row.watched,row.watchedAt,row.plays,row.localSpecial,row.eligible,row.firstAired,row.rating,row.myRating,row.runtime,row.overview,row.images]);}
export interface EpisodeRowsSnapshot { revision:number; count:number; scope:string; }
// Independent derived season state. Native datasource identity is stable.
export class EpisodeRowsOwner {
  readonly source:LazyRows<EpisodeDisplayRow>=new LazyRows<EpisodeDisplayRow>();
  private scope:string='';
  private value:EpisodeRowsSnapshot={revision:0,count:0,scope:''};
  snapshot():EpisodeRowsSnapshot{return this.value;}
  private publish():void{const version=this.source.publicationVersion();if(this.value.revision!==version||this.value.scope!==this.scope||this.value.count!==this.source.totalCount()){this.value={revision:version,count:this.source.totalCount(),scope:this.scope};}}
  clear():void{if(!this.scope&&!this.source.totalCount()){return;}this.scope='';this.source.replace([],[],[]);this.publish();}
  replace(scope:string,rows:EpisodeDisplayRow[]):void{
    let same=this.scope===scope&&this.source.totalCount()===rows.length;
    if(same){for(let i=0;i<rows.length;i++){if(this.source.idAt(i)!==rows[i].id.toString()){same=false;break;}}}
    this.scope=scope;
    if(!same){this.source.replace(rows,rows.map((row:EpisodeDisplayRow)=>row.id.toString()),rows.map((row:EpisodeDisplayRow)=>rowKey(row)));this.publish();return;}
    for(let i=0;i<rows.length;i++){
      const old=this.source.getData(i),row=rows[i];
      if(rowKey(old)!==rowKey(row)||old.originalTitle!==row.originalTitle){this.source.patchRow(row.id.toString(),row,rowKey(row));}
    }
    this.publish();
  }
  patchLocalWatch(scope:string,id:number,watched:boolean,at:number):boolean{
    if(scope!==this.scope){return false;}const index=this.source.indexOfId(id.toString());if(index<0){return false;}
    const old=this.source.getData(index);
    const row:EpisodeDisplayRow={id:old.id,number:old.number,title:old.title,originalTitle:old.originalTitle,watched:watched,eligible:old.eligible,firstAired:old.firstAired,rating:old.rating,myRating:old.myRating,runtime:old.runtime,overview:old.overview,images:old.images,watchedAt:watched?at:undefined,localSpecial:true};
    this.source.patchRow(id.toString(),row,rowKey(row));this.publish();return true;
  }
  updateTitle(scope:string,id:number,title:string):void{
    if(scope!==this.scope){return;}
    const index=this.source.indexOfId(id.toString());
    if(index<0){return;}
    const old=this.source.getData(index);
    const resolved=title||old.originalTitle||'';
    if(old.title===resolved){return;}
    const row:EpisodeDisplayRow={id:old.id,number:old.number,title:resolved,originalTitle:old.originalTitle,watched:old.watched,eligible:old.eligible,firstAired:old.firstAired,rating:old.rating,myRating:old.myRating,runtime:old.runtime,overview:old.overview,images:old.images,watchedAt:old.watchedAt,plays:old.plays,localSpecial:old.localSpecial};
    this.source.patchRow(id.toString(),row,rowKey(row));this.publish();
  }
}
