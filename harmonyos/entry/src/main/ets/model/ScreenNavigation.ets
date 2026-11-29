// Presentation-only route predicates. Identity is supplied by the existing account owner.
export function primaryChromeVisible(tab:string,detail:boolean):boolean{
  return !detail&&(tab==='progress'||tab==='discover'||tab==='library');
}
export function detailListCurrent(open:boolean,visible:boolean,detail:boolean,captured:string,current:string):boolean{
  return open&&visible&&detail&&!!captured&&captured===current;
}
export function validSettingsSection(section:string):boolean{
  return ['menu','account','general','appearance','spoilers','announcements','playback','backup','about'].includes(section);
}
