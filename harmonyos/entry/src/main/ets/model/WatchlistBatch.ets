// Android TraktExportWatchlistRunner: at most 250 of each media kind per request.
export interface WatchlistTarget {id:string;operationSeq:number;}
export interface WatchlistReservation {id:string;seq:number;}
export function watchlistBatches(rows:WatchlistTarget[]):WatchlistTarget[][]{
  const movies:WatchlistTarget[]=[],shows:WatchlistTarget[]=[],seen=new Set<string>();
  for(const row of rows){
    if(!/^(movie|show):[1-9][0-9]*$/.test(row.id)||!Number.isSafeInteger(Number(row.id.split(':')[1]))||
      !Number.isSafeInteger(row.operationSeq)||row.operationSeq<0||seen.has(row.id)){throw new Error('Invalid watchlist target');}
    seen.add(row.id);
    if(row.id.startsWith('movie:')){movies.push(row);}else{shows.push(row);}
  }
  const batches:WatchlistTarget[][]=[];
  for(let i=0;i<Math.max(movies.length,shows.length);i+=250){batches.push(movies.slice(i,i+250).concat(shows.slice(i,i+250)));}
  return batches;
}
export function observedWatchlistReservations(rows:WatchlistReservation[],ids:Set<string>):WatchlistReservation[]{
  return rows.filter((row:WatchlistReservation)=>ids.has(row.id));
}
