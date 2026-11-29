import { relationalStore } from '@kit.ArkData';
import { common } from '@kit.AbilityKit';
import { SpecialDecision, validSpecialDecision } from '../model/SpecialWatchOwner';
// Separate local-only database. No sync authority, no auto export, no
// modification of ordinary episode catalog or backup schema.
export class SpecialWatchStore{
 private db:relationalStore.RdbStore;
 constructor(db:relationalStore.RdbStore){this.db=db;}
 static async open(context:common.UIAbilityContext):Promise<SpecialWatchStore>{
  const db=await relationalStore.getRdbStore(context,{name:'showly_special_watches.db',securityLevel:relationalStore.SecurityLevel.S1});
  await db.executeSql('CREATE TABLE IF NOT EXISTS special_watch (scope TEXT NOT NULL,show_id TEXT NOT NULL,episode_id INTEGER NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(scope,show_id,episode_id))');
  return new SpecialWatchStore(db);
 }
 async read(scope:string):Promise<SpecialDecision[]>{
  if(!scope){return [];}
  const rows=await this.db.querySql('SELECT show_id,episode_id,payload FROM special_watch WHERE scope=?',[scope]);
  const result:SpecialDecision[]=[];
  try{while(rows.goToNextRow()){const row=JSON.parse(rows.getString(2)) as SpecialDecision;if(!validSpecialDecision(row)||row.media.id!==rows.getString(0)||row.id!==rows.getLong(1)){throw new Error('Invalid stored special watch');}result.push(row);}}finally{rows.close();}
  return result;
 }
 async write(scope:string,row:SpecialDecision):Promise<void>{
  if(!scope||!validSpecialDecision(row)){throw new Error('Invalid local special write');}
  await this.db.executeSql('INSERT OR REPLACE INTO special_watch(scope,show_id,episode_id,payload) VALUES(?,?,?,?)',[scope,row.media.id,row.id,JSON.stringify(row)]);
 }
}
