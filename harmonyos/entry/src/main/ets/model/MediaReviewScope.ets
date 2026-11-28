import { Media } from './Media';
import { MediaRecord } from './MediaState';
// An empty target preserves the original full preview. For a selected title,
// both movie and watchlist domains must use the same ID; no authority change.
export function reviewedRecords(rows:MediaRecord[],targetId:string):MediaRecord[]{
  return targetId?rows.filter((row:MediaRecord)=>row.media.id===targetId):rows;
}
export function reviewedMedia(rows:Media[],targetId:string):Media[]{
  return targetId?rows.filter((row:Media)=>row.id===targetId):rows;
}
