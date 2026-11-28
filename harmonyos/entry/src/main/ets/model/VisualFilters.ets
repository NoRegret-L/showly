// Presentation-only: preserve accepted upstream filter slugs and selection order.
export function filterDraftToggle(draft:string,value:string):string{
  const values=draft.split(',').filter((part:string)=>!!part);
  return (values.includes(value)?values.filter((part:string)=>part!==value):values.concat([value])).join(',');
}
export function discoverGenreLabel(slug:string):string{
  switch(slug){
    case 'action':return '动作';case 'adventure':return '冒险';case 'animation':return '动画';case 'anime':return '日本动画';
    case 'comedy':return '喜剧';case 'crime':return '犯罪';case 'documentary':return '纪录片';case 'drama':return '剧情';
    case 'fantasy':return '奇幻';case 'history':return '历史';case 'horror':return '恐怖';case 'science-fiction':return '科幻';
    case 'romance':return '爱情';case 'thriller':return '惊悚';case 'war':return '战争';case 'western':return '西部';
    default:return slug;
  }
}

// The filter layer is presentation-only. Ordinary data publications cannot
// change its route identity; actual route/account changes invalidate it.
export function visualFilterAllowed(kind:string,tab:string,mode:string,section:string):boolean{
  if(kind==='progress'){return tab==='progress'&&mode==='next';}
  if(kind==='discover'){return tab==='discover';}
  if(kind==='collection'){return tab==='library'&&section!=='lists'&&section!=='other';}
  return false;
}
export function visualFilterMatches(kind:string,captured:string,current:string,visible:boolean,detail:boolean,tab:string,mode:string,section:string):boolean{
  return !!kind&&!!captured&&captured===current&&visible&&!detail&&visualFilterAllowed(kind,tab,mode,section);
}
