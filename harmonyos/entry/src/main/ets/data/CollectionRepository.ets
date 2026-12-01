import { CollectionActionOwner, CollectionActionPlan, clearMembershipPin } from '../model/CollectionActionOwner';
import { Media } from '../model/Media';
import { MediaRecord } from '../model/MediaState';
import { PersonalLibraryRow } from '../model/PersonalLibrary';
import { ProgressFlag } from '../model/ProgressRules';
import { MediaStore, MembershipRecovery } from './MediaStore';
// Reuse MediaInputVersion's authoritative per-ID projection rather than
// maintaining a second cache. The durable snapshot format is unchanged.
export class CollectionRepository extends CollectionActionOwner {
  planIndexed(scope:string,item:Media,records:Map<string,MediaRecord>,row:PersonalLibraryRow|undefined,action:string):CollectionActionPlan|undefined{
    return this.plan(scope,item,records.get(item.id),row,action);
  }
  receipt(plan:CollectionActionPlan):MembershipRecovery{
    if(!this.current(plan)){throw new Error('Membership action expired');}
    return {scope:plan.scope,id:plan.id,payload:JSON.stringify(plan.record)};
  }
  // Caller owns the existing file lease and page/account fence. Recovery is
  // idempotent and only completes a local preference effect; never replays
  // the membership operation or any Trakt write.
  async recoverPins(store:MediaStore,scope:string,flags:ProgressFlag[],current:()=>boolean,save:(flags:ProgressFlag[])=>Promise<void>,id:string=''):Promise<ProgressFlag[]>{
    const pending=await store.membershipRecovery(scope);
    if(!current()){throw new Error('Membership recovery expired');}
    const targets=pending.filter((r:MembershipRecovery)=>!id||r.id===id);
    if(!targets.length){return flags;}
    const records=await store.load();
    if(!current()){throw new Error('Membership recovery expired');}
    const index=new Map<string,MediaRecord>();
    for(const record of records){index.set(record.media.id,record);}
    let next=flags;
    for(const row of targets){
      if(!current()){throw new Error('Membership recovery expired');}
      const record=index.get(row.id);
      if(record&&JSON.stringify(record)===row.payload){
        const updated=clearMembershipPin(next,row.id);
        if(updated!==next){await save(updated);if(!current()){throw new Error('Membership recovery expired');}next=updated;}
      }
      // Changed membership is not a license to replay an obsolete pin edit.
      await store.finishMembershipRecovery(row);
    }
    return next;
  }
}
