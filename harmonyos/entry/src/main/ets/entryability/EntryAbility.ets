import { AbilityConstant, UIAbility, Want } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';
import { hilog } from '@kit.PerformanceAnalysisKit';

import { configureVaultLock } from '../data/TokenVault';
import { traktAuth } from '../data/TraktAuth';
import { parseAnnouncementUri } from '../model/AnnouncementCoordinator';
import { memoryEvents } from '../model/CacheLifecycle';

export default class EntryAbility extends UIAbility {
  onCreate(want: Want, launchParam: AbilityConstant.LaunchParam): void {
    configureVaultLock(this.context.filesDir);
    if (want.uri) {
      if(parseAnnouncementUri(want.uri)){AppStorage.setOrCreate<string>('showlyAnnouncementRoute',want.uri);}
      else{traktAuth.receive(want.uri);}
    }
  }

  onNewWant(want: Want, launchParam: AbilityConstant.LaunchParam): void {
    if (want.uri) {
      if(parseAnnouncementUri(want.uri)){AppStorage.setOrCreate<string>('showlyAnnouncementRoute',want.uri);}
      else{traktAuth.receive(want.uri);}
    }
  }

  onMemoryLevel(level: AbilityConstant.MemoryLevel): void { memoryEvents.notify(); }

  onWindowStageCreate(windowStage: window.WindowStage): void {
    windowStage.loadContent('pages/Index', (err) => {
      if (err.code) {
        hilog.error(0x0000, 'ShowlyPreview', 'Page load failed: %{public}d', err.code);
      }
    });
  }
}
