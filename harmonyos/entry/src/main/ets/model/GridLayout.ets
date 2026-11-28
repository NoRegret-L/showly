// Android Config MAIN_GRID_SPAN=3, MAIN_GRID_SPAN_TABLET=6.
// Width is measured in vp; 600 follows Android sw600dp layout resources.
// Collection normal mode uses original tablet preference 1 or 2; retained
// HarmonyOS poster mode uses discovery density. No business filtering here.
export function wideGrid(width:number):boolean{return Number.isFinite(width)&&width>=600;}
export function validTabletColumns(value:number):boolean{return value===1||value===2;}
export function discoverGridSpan(wide:boolean):number{return wide?6:3;}
export function collectionGridSpan(wide:boolean,poster:boolean,tablet:number):number{
  return poster?discoverGridSpan(wide):wide&&validTabletColumns(tablet)?tablet:1;
}
export function gridEmptySlots(count:number,span:number):number[]{
  const result:number[]=[];for(let i=count;i<span;i++){result.push(i);}return result;
}
