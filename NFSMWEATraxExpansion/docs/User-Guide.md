# EA TRAX Expansion — 導入ガイド / Installation guide

0.5.0: Coreと対応するRuntimeの両方を7zから展開してください。The Run Converterは任意です。
Install both matching Core and Runtime 7z packages. The Run Converter is optional.
Runtime / Converter: https://github.com/Zakkey250/MW-EA-TRAX-Expansion/releases
更新時は既存INI・音源・追跡データ・Cacheを保持してください。Keep existing INIs, audio, pursuit data and Cache when updating.
JapaneseMetadata=1で元の日本語を表示（日本語対応フォントが必要）、0で英字表記です。
JapaneseMetadata=1 displays original Japanese metadata (Japanese-capable fonts required); 0 uses romanized text.
[Updates] Enabled=0で更新確認を無効化できます。Set [Updates] Enabled=0 to disable online release checks.

## 日本語

### 用意するもの

64ビット版Windows 10/11向けです。MOD本体は32ビットのMWに対応します。

- PC版 Need for Speed Most Wanted（2005）。対応対象はv1.3 ENのNFSPatcher版実行ファイル（通常版・4GB Patch適用版）です。別の実行ファイルでの動作は保証していません。
- 32ビットのASIローダー。未導入の場合は [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader) の公式配布からWin32版を用意し、公式手順に従って導入してください。ローダーが既に入っている場合はそのまま使用してください。
- 曲を追加する場合は、お手持ちのMP3・WAV・M4A、またはPC版Underground 2のインストール済みデータ。
- 変換データを保存できるディスク空き容量。生成データはMP3より大きくなり、再生成時には新旧両方を置く容量が必要です。

ゲーム本体、ASIローダー、UG2音源は付属しません。音楽の変換に必要なプログラムは付属しているため、Pythonや音声編集ソフトの追加インストールは不要です。

追加EA TRAXと追加追跡BGMの再生用キャッシュには、ゲームで直接再生できるEA-XA圧縮を使用します。非可逆圧縮のため音質にはわずかな変化があります。元の音源ファイルはそのまま残ります。安全のため統合キャッシュは2 GiB未満に制限し、超える場合は生成を停止して通知します。その場合は追加曲を減らしてください。

### インストール

1. ゲームを終了してCoreとRuntimeの7zを展開します。
2. 展開した `scripts` フォルダーを、MWのゲーム実行ファイルと同じフォルダーへコピーします。`scripts` の中にもう一つ `scripts` を作らないでください。
3. 下の説明に従って音源を追加します。The Run音源を追加しなくても、通常曲の追加機能を利用できます。The Runの追跡BGMは別配布のコンバーターで追加できます。
4. ゲームを起動します。初回の再生データ生成には数分以上かかる場合があります。「生成中」画面が出ている間は完了を待ってください。
5. 完了通知でOKを押すとゲームが終了します。**ゲームを1回起動し直すと、新しい音楽が反映されます。** 通知はゲームの設定言語に合わせて表示されます。

配置は次のようになります。

```text
ゲームのフォルダー/
  speed.exe
  scripts/
    NFSMWEATraxExpansion.asi
    NFSMWEATraxExpansion/
      NFSMWEATraxExpansion.ini
      Tracks/           MP3・WAV・M4Aを置く場所
      UG2MusicSFx/      UG2から取り出した2ファイルを置く場所
      Pursuit/          任意のThe Run変換後に作成される追跡BGM
      Runtime/          変換用プログラム（そのまま使用）
```

### 曲名HUDの位置

走行中の曲名パネルは、画面の縦横比に合わせて左上へ配置します。メイン／ガレージメニューの位置は従来どおりです。別のHUD配置MODで位置を調整する場合は、ゲーム終了中にINIの `[Main]` にある `HudAspectAssist` を `0` にしてください。初期値は `1`（有効）です。

### MP3・WAV・M4Aを追加する

ゲーム終了中に `Tracks` にファイルをコピーします。サブフォルダーのほか、Windowsのディレクトリシンボリックリンク・ジャンクション・ショートカット (`.lnk`) が使えます。`StreamerTracks` も同様です。リンク先への循環はたどらず、同じファイルへの複数のリンクは一曲にまとめます。ショートカットは、存在するローカルフォルダーまたは対応音源を直接指すものに限ります。引数付き・ネットワーク参照・URLショートカット等は対象外です。ショートカットのパスに含まれるシンボリックリンク／ジャンクションはたどりません。曲の追加・削除・差し替え後は次回起動時に必要なデータが生成されます。完了通知が出たらゲームを起動し直してください。

同名INIがない場合は、音源の曲名・アーティスト・アルバムタグからUTF-16 LEのINIを自動生成します。Track欄には英字表記、OriginalMetadata欄には元の情報を保存し、日本語表示が有効なら元の情報を表示します。読みタグがあれば優先し、不明な読みは推定するため、人名・固有名詞は必要に応じて修正してください。既存INIは上書きしません。タグがない曲名にはファイル名を使用します。M4AはAAC・ALACに対応し、DRMで保護された音源は対象外です。

曲名・アーティスト名を指定したい場合は、音源と同じ場所に同名のINIを作成します。例：`My Song.mp3` と `My Song.ini`。INIは省略できます。日本語を含むINIは「UTF-16 LE（BOM付き）」で保存してください。

ディレクトリリンクやショートカット経由の曲は、リンク先に同名INIがあれば読み取り専用で参照します。自動生成はMOD内の `TrackMetadata/Generated` で行い、リンク先へは書き込みません。手動で上書きするには、例えば `Tracks/Library.lnk/My Song.mp3` の設定を `TrackMetadata/Tracks/Library.lnk/My Song.mp3.ini` に置きます。配信用は `TrackMetadata/StreamerTracks`、曲ファイルへのショートカットなら `TrackMetadata/Tracks/My Song.lnk.ini` です。

```ini
[Track]
Title=My Song
Artist=My Artist
Album=My Album
Mode=ALL
```

`Mode` は `FE`（メニュー）、`IG`（走行中）、`ALL`（両方）から選べます。追加できる通常曲はUG2曲と合わせて最大94曲です。MP3・WAV・M4Aをフォルダー名を含むパス順に取り込み、その後にUG2曲を追加します。UG2の27曲をすべて使う場合、MP3・WAV・M4Aは67曲以内にしてください。

### Underground 2の音源を用意する

お手持ちのPC版Underground 2をインストールしてから、次の操作を行います。**`sdat.viv` は複数ファイルをまとめたアーカイブです。このMODは直接読み込めません。拡張子だけを `.mpf` や `.mus` に変えても使用できません。**

1. UG2のインストール先にある `SDATA\sdat.viv` を探し、作業用フォルダーにコピーします。標準的な場所の例は `C:\Program Files (x86)\EA GAMES\Need for Speed Underground 2\SDATA\sdat.viv` です。実際のインストール先に読み替えてください。
2. BIG4対応のアーカイブ抽出ソフトを用意します。例えば [FinalBIGv2](https://github.com/triatomic/finalBIGv2-2026) の開発元ページに配布先へのリンクがあります。抽出ソフトは本パッケージには付属しません。
3. コピーしたアーカイブを抽出ソフトで開きます。`.viv` がファイル選択に表示されない場合は「すべてのファイル」を選ぶか、**作業用コピーだけ**を `sdat.big` に改名して開いてください。
4. アーカイブ内の `PFDATA\MusicSFx.mpf` と `PFDATA\MusicSFx.mus` を探し、抽出機能で両方を作業用フォルダーへ取り出します。元のアーカイブには保存・書き戻しをしません。
5. 取り出した2ファイルを、MW側の `scripts\NFSMWEATraxExpansion\UG2MusicSFx` にコピーします。抽出時に `PFDATA` フォルダーができた場合は、その**中の2ファイルだけ**をコピーしてください。

最終的に、次の3ファイルが同じフォルダーに並んでいれば配置は完了です。

```text
UG2MusicSFx/
  MusicSFx.mpf
  MusicSFx.mus
  MusicSFx.metadata.ini   ← 付属の曲情報。残してください
```

2ファイルは同じUG2アーカイブから取り出した組で使用します。27曲分の表示情報は付属の `MusicSFx.metadata.ini` に設定済みです。ゲーム起動後の生成と再起動の手順は、MP3・WAV・M4Aの場合と同じです。

### The Runの追跡BGMを追加する（任意）

本パッケージにはThe Runの音源を含みません。MP3・WAV・M4A・UG2曲の追加機能は、The Runなしで動作します。追跡時はMW標準BGMを使用します。

1. PC版The Runをインストールします。
2. 別配布の `TheRunPursuitConverter.exe` をダウンロードして起動します。MWを終了しておいてください。
3. The RunとMWのインストール先を選び、「変換開始」を押します。変換には数分以上と、数GiBの作業用空き容量が必要です。
4. 完了後、MWを起動します。再生用キャッシュの生成が終わったら通知に従って起動し直してください。

コンバーターはインストール済みMODのFFmpegを使用します。Pythonや別の音声ツールの導入は不要です。初期の対応対象は検証済みPC版音源レイアウトです。音源が一致しない版はエラーで停止します。既存の追跡データは置き換え前に `Pursuit-backup-日時-識別子` へ退避します。ゲームの元データは変更しません。

### 設定と追跡BGM

`NFSMWEATraxExpansion.ini` をテキストエディターで開くと、各項目の日英説明を読めます。最初は変更不要です。設定名・曲名はそのままにし、右側の値だけを変更してください。

- `[Main]`：MOD全体、MP3・WAV・M4Aの取り込み、UG2曲の取り込み、追加通常曲の音量、曲数上限を設定します。変更はゲーム終了中に行います。音量を変えると通常曲の再変換が必要です。
- `[Pursuit]`：変換済みのThe Run 8曲とMW標準追跡BGMから、追跡開始ごとにランダムで選びます。曲の `true` は使用、`false` は除外です。`Vanilla` はMW標準追跡BGMです。同じ曲が続く場合があります。
- `Mode=Random` は各曲のtrue/falseを無視し、MW標準と導入済みの全追跡曲から選びます。`Mode=List` はtrueの曲だけからランダムで選びます。未指定の曲はListでは除外し、対象が空ならMW標準BGMを使用します。
- 特定の追跡曲だけを使う場合は `TestMode=true` にし、`TestTrack` にリストの曲名をそのまま指定します。通常のランダム選曲へ戻すには `TestMode=false` にします。

曲別設定は次の追跡開始時に反映されます。再生中の曲は途中で切り替わりません。`Enabled` の変更後はゲームを起動し直してください。The Run追跡BGMの音量はコンバーターで調整されます。`Pursuit/Pursuit.ini` は編集不要です。

### 困ったとき・削除方法

- UG2曲が出ない：2ファイルの名前と配置を確認してください。`sdat.viv` のまま、1ファイルだけ、または `UG2MusicSFx/PFDATA` の中に置いた状態では取り込めません。`LoadMusicSFx=1` と曲数上限も確認してください。
- 新しい曲が反映されない：生成完了後にゲームを起動し直してください。再生成が必要な場合はゲームを終了し、MODフォルダー内の `Cache` を削除してから起動します。
- 生成に失敗する：空き容量とフォルダーへの書き込み権限を確認してください。詳細はMODフォルダーの `Cache/Build.log` と `NFSMWEATraxExpansion.log` に記録されます。
- 更新する：ゲーム終了中に設定ファイルと追加した音源をバックアップします。設定済みINIは保持し、必要な設定を引き継いでください。
- 削除する：ゲームを終了し、追加した音源を退避したうえで `scripts/NFSMWEATraxExpansion.asi` と `scripts/NFSMWEATraxExpansion` フォルダーを削除します。

## English

### Requirements

Use 64-bit Windows 10/11. The ASI itself targets the 32-bit MW game.

- Need for Speed Most Wanted (2005), PC edition. The supported executable is NFSPatcher for v1.3 EN, both unpatched and with the 4GB Patch applied. Compatibility with other executables is not guaranteed.
- A 32-bit ASI loader. If needed, obtain the Win32 version of [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader) and follow its official installation instructions. Keep your existing loader if one is already installed.
- Your own MP3/WAV/M4A files or an installed PC copy of Underground 2, if you want to add music.
- Free disk space for converted audio. Generated data can be larger than the MP3 originals; rebuilding requires room for both old and new data.

The game, ASI loader and UG2 audio are not included. Audio conversion programs are included; no separate Python or audio editor installation is needed.

Added EA TRAX songs and pursuit music use EA-XA compressed playback caches that the game can play directly. This is lossy compression, so audio quality changes slightly; your original audio files are preserved. A safety limit keeps the combined cache below 2 GiB. If it would exceed that limit, generation stops with a notice; reduce the number of added tracks before retrying.

### Installation

1. Close the game and extract both the Core and Runtime 7z packages.
2. Copy its `scripts` folder into the folder containing the MW executable. Do not create a second `scripts` folder inside the first.
3. Add music using the instructions below. The Run pursuit music is optional and is prepared using the separately available converter.
4. Start the game. First-time generation may take several minutes or longer. Wait while the generation screen is displayed.
5. Click OK on the completion notice to close the game. **Start the game once more to use the new music.** Generation and completion notices follow the game's configured language.

```text
Game folder/
  speed.exe
  scripts/
    NFSMWEATraxExpansion.asi
    NFSMWEATraxExpansion/
      NFSMWEATraxExpansion.ini
      Tracks/           Your MP3/WAV/M4A files
      UG2MusicSFx/      The two extracted UG2 files
      Pursuit/          Optional pursuit music created by the converter
      Runtime/          Conversion programs; keep as supplied
```

### Song HUD position

The in-world song panel is positioned at the upper left for your screen's aspect ratio. Main and garage menu positions stay unchanged. If you use another MOD to position this HUD, close the game and set `HudAspectAssist=0` under `[Main]` in the INI. The default is `1` (enabled).

### Adding MP3/WAV/M4A music

With the game closed, copy audio files into `Tracks`. Subfolders, Windows directory symbolic links, junctions and shortcuts (`.lnk`) are supported here and in `StreamerTracks`. The same resolved file is imported once, and directory cycles are not traversed. A shortcut must point directly to an existing local folder or supported audio file. Shortcuts with arguments, network paths, or intervening filesystem redirectors, and URL shortcuts, are ignored. Adding, removing or replacing music triggers the necessary generation on the next launch. Restart the game when the completion notice appears.

When no matching INI exists, title, artist and album tags create a UTF-16 LE INI automatically. Track fields retain romanized text; OriginalMetadata retains the original text used when Japanese display is enabled. Reading tags are preferred; unknown readings are estimated and can be corrected manually, especially for names. Existing INIs are never overwritten. Missing title tags fall back to the filename. M4A supports AAC and ALAC; DRM-protected audio is not supported.

To specify display information, create an optional INI next to the audio with the same base name, such as `My Song.mp3` and `My Song.ini`. Save INIs containing Japanese text as UTF-16 LE with BOM.

For audio reached through a directory link or shortcut, existing sidecars at the source may be read, but new sidecars are generated under the MOD's `TrackMetadata/Generated` directory. For example, override `Tracks/Library.lnk/My Song.mp3` at `TrackMetadata/Tracks/Library.lnk/My Song.mp3.ini`, and a shortcut to one file at `TrackMetadata/Tracks/My Song.lnk.ini`. Use `TrackMetadata/StreamerTracks` for Streamer Mode overrides. The linked directory is not written to.

```ini
[Track]
Title=My Song
Artist=My Artist
Album=My Album
Mode=ALL
```

Choose `FE` for menus, `IG` for driving or `ALL` for both. The total limit is 94 added normal tracks, including UG2 music. MP3/WAV/M4A files are imported in path order, including folder names, followed by UG2 tracks. To include all 27 UG2 songs, use no more than 67 MP3/WAV/M4A tracks.

### Preparing Underground 2 music

Install your own PC copy of Underground 2 first. **`sdat.viv` is an archive containing multiple files. This MOD cannot read it directly. Renaming it to `.mpf` or `.mus` does not work.**

1. Locate `SDATA\sdat.viv` in your UG2 installation and copy it into a working folder. A typical location is `C:\Program Files (x86)\EA GAMES\Need for Speed Underground 2\SDATA\sdat.viv`; use your actual installation path.
2. Obtain an archive extractor supporting BIG4. For example, the developer's [FinalBIGv2 page](https://github.com/triatomic/finalBIGv2-2026) links to a public download. An archive extractor is not included in this package.
3. Open the copied archive in the extractor. If `.viv` is hidden by the file filter, select “All files” or rename **only the working copy** to `sdat.big` and open it.
4. Find `PFDATA\MusicSFx.mpf` and `PFDATA\MusicSFx.mus` inside the archive. Extract both into your working folder. Do not save changes back to the original archive.
5. Copy the two extracted files into MW's `scripts\NFSMWEATraxExpansion\UG2MusicSFx` folder. If extraction created a `PFDATA` folder, copy **the two files inside it**, not the folder itself.

The final layout must be:

```text
UG2MusicSFx/
  MusicSFx.mpf
  MusicSFx.mus
  MusicSFx.metadata.ini   ← Included track information; keep this file
```

Use a matching pair from the same UG2 archive. Display information for its 27 songs is already supplied in `MusicSFx.metadata.ini`. Start the game, wait for generation and restart when prompted, just as for MP3/WAV/M4A music.

### Adding The Run pursuit music (optional)

The Run audio is not included. MP3/WAV/M4A and UG2 imports work without The Run; pursuits use stock MW music until a pursuit pack is installed.

1. Install your PC copy of The Run.
2. Download and open the separately supplied `TheRunPursuitConverter.exe`. Close MW first.
3. Select both game installation folders and click Convert. Allow several minutes or longer and several GiB of working space.
4. After completion, launch MW. Wait for its playback cache to finish and restart when prompted.

The converter uses FFmpeg from your installed MOD. No separate Python or audio tools are required. Initial support covers the verified PC audio layout; mismatched source data is rejected. Existing pursuit data is moved to a `Pursuit-backup-date-id` folder before replacement. Original game files remain unchanged.

### Settings and pursuit music

Open `NFSMWEATraxExpansion.ini` in a text editor for Japanese and English explanations of each setting. The defaults are ready to use. Keep setting names and song names unchanged; edit only the values on the right.

- `[Main]` controls the MOD, MP3/WAV/M4A and UG2 imports, added normal-track volume and the track limit. Edit these settings with the game closed. Changing volume requires normal tracks to be converted again.
- `[Pursuit]` randomly chooses from the eight converted The Run scores and stock MW pursuit music at each pursuit start. Set a song to `true` to include it or `false` to exclude it. `Vanilla` means stock MW pursuit music. Repeats are possible.
- `Mode=Random` ignores per-song switches and selects from stock music and all installed pursuit scores. `Mode=List` selects randomly only from songs set to true. Unspecified songs are excluded from List; an empty list falls back to stock music.
- To use one specific pursuit score, set `TestMode=true` and copy its exact listed name into `TestTrack`. Return to normal random selection with `TestMode=false`.

Song switches take effect at the next pursuit start without interrupting the current music. Restart after changing `Enabled`. The converter adjusts pursuit score volume separately. You do not need to edit `Pursuit/Pursuit.ini`.

### Troubleshooting and removal

- Missing UG2 music: check both filenames and their location. A raw `sdat.viv`, a single file, or files nested under `UG2MusicSFx/PFDATA` will not work. Also check `LoadMusicSFx=1` and the track limit.
- New music is missing: restart after generation finishes. To regenerate data, close the game, delete only the MOD's `Cache` folder and start the game again.
- Generation fails: check free space and write access to the folder. Details are recorded in `Cache/Build.log` and `NFSMWEATraxExpansion.log` inside the MOD folder.
- Updating: close the game and back up your settings and added audio. Preserve configured INI files and transfer settings as needed.
- Removing: close the game, move your added audio somewhere safe, then remove `scripts/NFSMWEATraxExpansion.asi` and the `scripts/NFSMWEATraxExpansion` folder.

## Manual refresh / 手動で再生成

The game checks for changed audio, links and shortcuts at startup and reuses its cache when unchanged. To prepare a changed playlist before launching, open PowerShell in the game directory **with the game closed**:

```powershell
$mod = (Resolve-Path '.\scripts\NFSMWEATraxExpansion').Path
& "$mod\Runtime\BuildCache.exe" --mod-root "$mod"
```

Exit code 0 is a cache hit, and 2 is a successful rebuild. Add `--force` to rehash and re-encode the selected cache even if the files have matching sizes and timestamps. Original audio and user settings are not changed. The command uses the configured Streamer Mode unless explicitly overridden.

曲の追加・削除・更新・ショートカットのリンク先変更は起動時に検知します。ゲームを閉じた状態で上記コマンドを実行して、次回起動前に準備することもできます。終了コード0はキャッシュ再利用、2は生成成功です。`--force` を付けるとサイズ・更新日時が同じ場合でも再照合・再エンコードします。

## Display and troubleshooting / 表示・トラブル調査

At startup, missing settings and their explanations are added automatically from the ASI's embedded defaults. Existing values, comments, custom keys and encoding are preserved. A complete INI is not rewritten. / 起動時、本体INIの不足項目と説明を自動補完します。既存値・コメント・独自項目・文字コードを保持し、補完済みなら書き直しません。

`[Main] SwapArtistAlbum=true` exchanges Artist/Album for all added songs. Live edits apply on the next native UI/HUD refresh; no per-song INI edits or cache generation are needed. Set false to restore the original presentation.

`[Main] Logging=false` is the default. Set true and restart to capture runtime diagnostics. With logging off, diagnostic polling and log writes are skipped. Cache generation still keeps Build.log to explain generation errors. Summarize a playback incident before reporting; see Release-0.5.0.md for the requested context.

`SwapArtistAlbum=true`で追加曲すべてのArtist/Album表示を本体INIだけで一括交換します。起動中の変更は次回の一覧・HUD更新時に反映されます。曲別INI変更やキャッシュ再生成は不要です。falseで元に戻ります。

`Logging=false`が規定です。trueにして再起動すると調査ログを記録します。OFFでは診断状態の読み取りとログ出力を省きます。生成失敗を確認できるようキャッシュ生成のBuild.logは残ります。再生停止が起きた場合は、先に症状を簡潔にまとめてからご報告ください。
