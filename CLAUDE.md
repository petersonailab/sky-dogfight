# 蒼穹纏鬥 Sky Dogfight — 給 Claude Code 的專案說明

## 工作方式
- 一律用繁體中文回覆。使用者不是程式老手：用白話說明改了什麼、要怎麼看到效果。
- 需要查的資料直接查，不用先問要不要查。
- 改完的流程：改 `src/` → `python3 build.py` → 跑相關測試、看截圖 → commit → 進 `main`。
- 網站由 GitHub Pages 從 `main` 分支根目錄發布，改動進 `main` 約 1 分鐘後上線。雲端工作階段先推工作分支，測試通過後**直接建立 PR 並 squash 合併到 `main`，不用再問**（使用者 2026-12-22 同意以後都這樣做），再確認發布完成、線上的版本代號是新的，最後告訴使用者改了什麼、怎麼看到。

## 專案概要
- 瀏覽器多人空戰遊戲，正式網址：https://petersonailab.github.io/sky-dogfight/
- 沒有外部函式庫、沒有打包工具：自製 WebGL2 繪圖引擎（舊裝置自動退回 WebGL1 簡化畫法）、合成音效，整個遊戲是一個 `index.html` 加上 `models/*.bin`。天空、雲、海、座艙、塗裝、音效都由程式即時產生，沒有圖檔或音檔。
- 連線：公開 MQTT（WSS）伺服器配對與轉送，再盡量改成 WebRTC 直連。
- 遊戲裡的文字都是繁體中文。repo 是公開的，不要放個人資料或金鑰。

- **目前只做電腦版**（使用者 2026-12-22：「手機不用管了，先讓手機沒辦法玩，全力優化電腦的版本就好」）。只有觸控的裝置（手機、平板）在 `Main.boot` 一開始就顯示 `#pcOnly`「請用電腦玩」，什麼都不載入；判斷在 `src/85_input.js` 的 `TOUCH_ONLY`，有觸控螢幕的筆電照常能玩。觸控操作的程式和測試都還留著，要重新開放就把 `PHONES` 改成 `true`；測試用 `window.__PHONES__ = true` 打開。新功能不用再顧手機。

## 檔案
- `src/*.js` 依檔名順序串成一支程式，模組之間用全域名稱互相呼叫：
  - `00_core` 數學（V3、Q、M4）與小工具；`10_gl` WebGL 核心（程式編譯、貼圖、繪圖目標、攝影機）和共用的著色器片段（大氣 `GLSL_ENV`、打光 `GLSL_LIGHT`、雲遮蔽 `GLSL_VEIL`）
  - `11_envgen` 環境產生器：大氣散射、立體雲的體積與光照、雜訊、海浪（整個函式會轉成文字丟進 Web Worker，**不能用到任何全域變數**）；`12_sky` 畫質等級 `GFX`、四個時段 `SKIES`、`Env`（資料與每幀 uniform）、天空＋海面著色器、反射用的環境貼圖；`13_clouds` 立體雲（低解析度 ray march＋時間累積）和 WebGL1 用的貼片雲；`14_post` 泛光、鏡頭、色調、反鋸齒
  - `15_draw` 飛機材質（程式模型 `plane`、精細模型 `hd`）、尾焰、陰影貼圖 `Shadow`、環境遮蔽 `AO`；`20_mesh` 網格產生器（`new MB(true)` 是細緻版：平滑曲面、真正的翼剖面）
  - `21_aircraft` 飛彈表 `MISSILES`、機型表 `AC_DEFS`（數值、掛載、塗裝、程式模型）；`22_hd` 精細模型載入（材質 `HD_MAT`、噴口修正 `HD_FLAME`）；`23_skins` 程式模型的塗裝貼圖（面板線、鉚釘、機徽、機號）
  - `30_world` 戰區與重生點（20 × 20 公里開放天空）；`40_fx` 粒子 `FX`、尾煙帶 `Trails`、曳光 `FXQ`（尾煙帶是一整條三角形帶，每點 2 個頂點）；`45_audio` 音效；`50_plane` 飛機（飛行模型、遠端外插、舵面、凝結雲與尾跡、尾焰）
  - `55_weapons` 機砲、飛彈、熱焰彈、雷達鎖定；`60_ai` AI 飛行員；`68_webnet` MQTT＋WebRTC 傳輸；`70_net` 連機核心
  - `75_game` 回合與重生、飛彈補充；`78_mfd` 向量字體 `Pen`、多功能顯示器 `MFD`（hsd／fcr／sms／rwr／eng）與二戰機的指針儀表；`79_cockpit` 3D 座艙（眼睛位置 `EYE`、各機配置 `COCK`）；`80_hud` 抬頭顯示器；`85_input` 操作與攝影機；`90_ui` 選單、設定、規格表；`99_main` 主迴圈
- `src/page.html`：版面與 CSS。
- `build.py` 產生：`index.html`（正式網站，要 commit）、`dist/skydogfight.html`（Claude Artifact 版，載不到 .bin，只有程式模型）、`test/game.html`（有測試掛鉤 `window.__df` 和模擬的 Claude room）、`test/web.html`（測真正的網路傳輸）。`python3 build.py gallery` 產生機型圖鑑 `test/gallery.html`。
- **不要直接改 `index.html`**，改 `src/` 再執行 `build.py`。
- `build.py` 會依原始碼內容算出五碼版本代號，顯示在「設定」和「飛行選單」的標題右邊。使用者回報問題時，先對照這個代號，確認對方看到的是不是新版。

## 測試
- 拍照看外觀最方便的是 `python3 test/look.py`（說明在檔案開頭）：一次載入可以拍多張，模式有 `orbit`（繞著飛機）、`fly`（含 HUD）、`cockpit`（座艙）、`menu`（選單），時鐘固定以 60 幀前進，再慢的電腦拍出來都正確。例：`python3 test/look.py a:orbit:idf:yaw=150,dist=15 b:cockpit:su27 c:fly:rafale:pull=1,ab=1,n=60`。
- 在 repo 根目錄開伺服器：`python3 -m http.server 8765 --bind 127.0.0.1`，測試都連 `http://127.0.0.1:8765/test/game.html`。
- 需要 Python 的 Playwright 和 Chromium（`pip install playwright`、`python3 -m playwright install chromium`）。腳本用 SwiftShader 軟體繪圖，沒有 GPU 也能跑；截圖存在 `test/shots/`（不進版控）。
- 軟體繪圖很慢（現在約 0.3 秒一幀），一次最多同時跑兩個會畫圖的測試；遊戲每幀最多算 0.1 秒，所以遊戲時間會比真實時間慢；量時間要用遊戲時間（參考 `test/reloadtest.py`）。
- 常用測試：
  - `python3 test/sim2.py 60 jet 7`、`python3 test/sim2.py 60 prop 6`：AI 混戰 60 秒，檢查 NaN、撞地、武器使用
  - `python3 test/mp.py`：兩個分頁連機（模擬 room）；`python3 test/webmp.py [p2p|relay]`：真正的 MQTT／WebRTC 流程（會自己開 `node test/mqtt_broker.js`，和 `mobile_web.py` 用同一個連接埠，不能同時跑）
  - `python3 test/reloadtest.py`：飛彈補充與熱焰彈冷卻；`python3 test/guntest.py`：機砲過熱、MICA 鎖定時間、雷達與鎖定距離；`python3 test/evade.py [net]`：三九機動（含真實飛行模型）和熱焰彈齊射，`net` 是兩人連線；`python3 test/baytest.py [net|cam]`：F-22 彈艙（哪一間開、飛彈何時離開、何時關門；`net` 兩人連線；`cam` 是 HUD 的彈艙小畫面；`shots` 拍一次發射的連續照片）；`python3 test/inputtest.py`：手機搖桿與按鈕（多指觸控、手指滑出、被系統取消）和各種滑鼠滾輪換彈
  - `python3 test/hmstest.py [keys] [lock] [phone]`：頭瞄、自由視角和按鍵；每架噴射機的鎖定角度與側向命中；手機的頭瞄鈕和右半邊拖曳（測試瀏覽器真的鎖定滑鼠後會慢到不能用、還會送出亂跳的移動，所以只確認一次，之後用假的）
  - `python3 test/pctest.py [mouse] [settings] [fit]`：電腦專用的部分（滑鼠鎖定、設定、全螢幕、自動選畫質、各種視窗大小的儀表排版）；`python3 test/pconly.py`：哪些裝置能玩、哪些被擋
  - `python3 test/hdload.py`：精細模型的下載（慢速、斷線、沒回應、檔案不見、第二次打開）；`python3 test/webkit.py`：在 WebKit（Safari 的核心，使用者用 Mac）載入、飛行、進座艙，安裝方法寫在檔案開頭。**改了載入、貼圖或 WebGL 的寫法，兩種核心都要測**
  - `python3 test/soak.py 45 jet [畫質 1-4]`（或 `prop`）：會畫圖的 AI 實戰，快速換回合（換天空）、切換座艙和頭瞄，抓腳本錯誤和 WebGL 錯誤
  - 外觀截圖：`test/hdview.py <stores|flames|prop|propfront|close> <機型…>`、`test/hdsurf2.py`（舵面）、`test/mslfly.py`（飛行中的飛彈）、`test/procshots.py`（程式模型）、`test/hdshots.py`（機庫）
  - `test/perfhd.py`：精細模型與程式模型的畫面時間比較

## 遊戲數值
- 十架噴射機（F-16V、F-22A、F-15E、F-14A、Su-27、Su-30、颱風、陣風 F3-R、幻象 2000-5、經國號）和新三架的機砲，數值來自使用者給的表，**使用者沒要求就不要改**。MiG-21bis 和四架螺旋槳機是估計值（`est: true`）。
- 飛彈（`MISSILES`）用使用者的兩份表：**傷害、鎖定距離、鎖定時間**和 `fov1` 是第一份（使用者說不要改）；極速 `mach`、過載 `g`、加速時間 `accT`、近炸距離 `prox`（從飛機外殼算，會加上 `hitR`）、紅外線彈鎖定圈 `fov`（×2）、導引頭角度 `gim`、最遠距離 `far` 是第二份（War Thunder 數值表）。轉向先換成 G × 0.5（30 G＝15°/秒），**再由 `MSL_HOT` 把所有飛彈一起加成**（使用者要求每種飛彈都非常靈活、非常快：極速 M4.7–8.7、轉向 84–145°/秒、1–2 秒加速到極速）；要整體調強或調弱只改 `MSL_HOT`。被熱焰彈騙走的機率 `decoy` 是依表上的抗干擾方式自訂的。Meteor 不在第二份表上，全部沿用第一份。R-3R、R-60M 的傷害和鎖定時間是估計值。
- 使用者訂的通則：所有噴射機雷達 12 公里；所有雷達彈鎖定 11.5 公里（`LOCK_RAD`）、短程紅外線彈 5 公里（`LOCK_IR_SHORT`）；熱焰彈冷卻一律 1.5 秒（新機型的表上寫 5 秒，照通則改成 1.5）。MICA IR 是中程紅外線彈（11.5 公里，`lockTr` 依距離 1.1–2.0 秒）。
- 機砲兩種：一般是彈藥制（`ammo`）；陣風、Su-30、F-15E 是過熱制（`st.heat = { t: 連射秒數, cool: 每秒散熱比例, lock: 過熱冷卻秒數 }`，`st.spin` 加特林轉速，`st.spread` 散布全角，`st.bullet` 彈速 m/s）。`gunDmg` 由表上的每秒傷害換算（實際每發傷害是 `gunDmg × 1.35`）。測試：`test/guntest.py`。
- `perfOf()` 把表上的數值（km/h、°/s）換成飛行模型參數。
- 飛彈補充：`src/75_game.js` 的 `RELOAD_RAD`、`RELOAD_IR`（目前都是 7 秒補 1 枚）。熱焰彈冷卻：每架的 `st.flareCd`（噴射機都是 1.5 秒）。
- 三九機動（`src/55_weapons.js` 的 `BEAM`）：飛彈在玩家（不含 AI）的正側方 ±30° 內維持 0.35 秒就脫鎖，0.8 秒後自爆。連線時發射方和被攻擊方各自判定，任何一方成立就不會命中。這兩個數字是用真實飛行模型測出來的（反應 0.7 秒的人，斜向約 4–5 公里外、正對或正背約 7 公里外來得及）。提示畫面是 `HUD.threeNine`；飛彈追丟玩家時（三九機動、熱焰彈、飛過頭）記在 `pl.evaded`，HUD 顯示「飛彈脫鎖」。
- 熱焰彈齊射（`W.salvo`、`updateSalvo`、`throwFlare`）：按一次在 `st.flareDur`（表上的 1.6 秒）內往兩側灑出 24 對（「流暢」減半、離鏡頭遠的飛機更少）。每枚追著該機、3.5 公里內的飛彈，每次齊射只擲一次骰子（`decoy`），發數不影響機率。封包格式沒變，收到對方的 `F` 事件就在自己這邊重播一次齊射。
- F-22 的彈艙（使用者 2026-12-23 要求，`def.bays`）：0／1 是主彈艙左／右半邊，2／3 是左／右側彈艙。時間都在 `src/50_plane.js` 的 `BAY`（秒）：`open` 開門、`out` 按下到飛彈離開、`stay` 飛彈離開後保持打開、`shut` 關門。按下發射時 `W.stow` 把飛彈放在艙內（`m.t` 從 `-BAY.out` 數到 0），`W.inBay` 讓它跟著飛機；`t < 0` 的飛彈不會命中、不出現在警告和雷達上，這時被擊落飛彈就作廢。`Plane.bay` 是四間各自的開度，`poseBays` 轉成艙門（`door`）和側彈艙伸出的發射架（`slide`）的位置。封包格式沒變：對方收到還在機身旁邊的飛彈（`remoteMissile`），就自己打開那一間。
- 頭瞄（`src/55_weapons.js` 的 `HMS`）：鎖定圈大小、距離、時間都用飛彈表的數值，只是圓心從機頭改成視線 `pl.hms`。紅外線彈到該飛彈的導引頭角度 `gim`（45–90°），雷達彈到該機的雷達掃描角（`hmsLimit`）；放開後鎖定保留 3 秒；看著的目標 5 公里內算看得到。AI 不用頭瞄。
- 飛彈很快，所以 `W.updateMissiles` 把一幀拆成 17 毫秒的小步，敵機位置也跟著內插（低幀數才不會穿過目標）；轉彎太急時會自動減速，不會繞著目標打轉。連線時命中由被打的那一方判定，他看到的飛彈位置是估算的，所以 `fuseCheck` 對別人的飛彈多給一點範圍。
- 尾焰：`def.flame: 'ru'` 是藍色（Su-27、Su-30、MiG-21），其他是橘紅色，顏色在 `src/15_draw.js` 的 `FLAME_PAL`。

## 繪圖引擎
- 每一幀的順序在 `src/99_main.js` 的 `renderWorld`：陰影貼圖 → 環境貼圖（每幀更新八分之一）→ 雲 → 場景（座艙 → 天空海面 → 飛機 → 半透明特效 → 座艙玻璃）→ `Post`。選單的飛機在 `UI.renderHangar`，步驟相同。
- 每個像素看出去的方向（`R.cam.ivp`）是用視角和鏡頭方向直接寫出來的，**不要改回數值反矩陣**：遠近平面差太多，捨入誤差會讓天空、雲、海的一側偶爾一起跳動好幾個像素（2026-12-23 拍宣傳片時發現並修正）。
- 場景用線性光（HDR）計算：大氣外的陽光 = 1，白雲約 0.2；曝光 `SKIES[].expo` 只在輸出時乘一次（`outSolid`／`outOver`／`outAdd`）。顏色寫在程式裡的（塗裝、粒子）是一般螢幕色，著色器裡會先轉成線性。
- 環境光和反射都從等距柱狀的環境貼圖取樣（`probeTap`）：模糊層在正上、正下方只剩一圈 8 格，機翼上下表面剛好朝那裡，所以越靠近兩極就越混入整圈平均，不然會出現一條明暗接縫。貼圖凹凸（`bump`）的坡度用三角形本身的平面算，不能用平滑法線（有些模型的法線歪很多，會變成雜點）。
- 雲不是後製疊上去的：每個物體自己依距離套用前方的雲（`through()`、`veil()`），所以飛機可以飛進雲裡。
- 雲的位置由固定種子產生，所有玩家相同；回合數決定時段（`Env.load(回合 - 1)`），所以連機時大家看到同一片天空。
- 沒有浮點貼圖或 WebGL2 的裝置（或網址加 `?gl1`）走 `R.direct`：著色器直接輸出到螢幕，雲改用貼片。改著色器後兩條路都要試（`python3 test/look.py -u gl1 …`）。
- 著色器迴圈裡取貼圖一律用 `textureLod`（Windows 的 D3D 編譯器不接受迴圈裡的自動 mip）；頂點和片段著色器不要共用同名 uniform；`//` 註解不要寫在同一行程式碼的中間。
- 畫質四級在 `GFX.LV`（4「極致」的 `ss` 是超取樣倍數，`Post` 的 `uSS` 負責平均）；第一次打開時由 `GFX.guess()` 依顯示卡名稱選（`UI.startLevel`，不會蓋過玩家自己選的）。`GFX.tick` 依幀時間調整解析度，降了沒有變快就還原（代表瓶頸不在顯示卡）；找到的解析度記在 `prefs.lvl`，下次從那裡開始。
- 光束（`SH.ray`、`Post.beams`）只有「精緻」以上，而且太陽被雲或飛機遮住時才明顯。
- **模型檔的下載**（`HD.file`）：GitHub Pages 每次發布都把所有檔案標成新的，所以模型檔另外存在瀏覽器的 Cache Storage（`skydogfight-models`），名稱帶內容指紋，`build.py` 會把 `models/*.bin` 的指紋和大小填進 `HD_FILES`；改了模型檔要重新 `build.py`。選單裡看著的機型（`HD.top`）優先下載和上傳，它的檔案下載時不開始別的下載（`HD.room`），斷線自動重試，等待時顯示進度（`UI.modelNote`）並改用細緻版替代模型（`HD.stand`）。失敗原因看得到：「設定」的顯示卡那一行有「精細模型 n／15」和錯誤。
- **不要讓畫面頓一下**：載入的模型每幀只交給顯示卡一小塊（`HD.turn`／`pulse`，大貼圖切成條）；環境遮蔽的結果用 fence 等好了才讀（`AO.fetch`；有彈艙的飛機量兩次，關門和開門，每個頂點取比較亮的）；只有飛行時才用到的著色器和座艙，在選單時先對著空的範圍畫一次（`Main.rehearse`）；座艙儀表每幀最多上傳一張（`Cockpit.EVERY`）。新增只在飛行中出現的著色器時，記得加進 `rehearse`。
- 天空、海浪、雲由最多四個 Web Worker 同時計算（`Env.pool`），完成的先後不固定。

## 介面
- HUD 的綠色線條和字都是 `Pen` 畫的向量字（只有大寫英數字）；中文用 `HUD.text`。多功能顯示器的頁面只畫一次，外部視角（`HUD.corners`）和 3D 座艙（`Cockpit.put`）共用。外部視角的四個顯示器是獨立的 canvas 元素（`#disp`，`HUD.panels`），只有內容更新時才重畫，外框只畫一次。左邊兩個雷達是使用者要求放大的（`300 * u`、`190 * u`）。
- 彈艙小畫面（`HUD.bayCam`、`Main.bayView`）：機外視角從後面看不到機腹，所以 F-22 的艙門打開時，武器頁上方多一個顯示器。外框和文字由 HUD 畫，洞裡的畫面是場景畫完後，換一台固定在飛機上的攝影機（位置在 `Main.bayCams`）把自己的飛機和飛彈再畫一次，畫完要把攝影機、雲和燈光還原。設定裡的開關是 `UI.prefs.bayCam`；WebGL1 沒有這個畫面。選單的展示在 `UI.renderHangar`（20 秒一輪，沒有人在轉飛機時鏡頭才會繞到下面）。
- HSD 的距離不是等比例：`rr()` 把近處放大（4 公里在半徑一半的地方），圓圈上標的公里數是對的。
- 敵機標籤（`HUD.labels`）會避開彼此、方框和 HUD 的數字：五個位置依序找空的，都沒有就只留名字。新增固定的 HUD 元素時把範圍加進 `busy`。
- `HUDG` 是 HUD 玻璃的角度大小，`79_cockpit` 的玻璃模型和 `80_hud` 的範圍都用它。
- 選單的元件 id 有測試在用（`#goBtn`、`#tabPractice`、`#netNote`、`#inviteBtn`、`#nameIn`…），不要改名。

## 操作
- 鍵盤滑鼠：左鍵／F 機砲、空白鍵飛彈、右鍵按住自由視角（頭瞄）、R 按住看向最近的敵機、C 看後方。陣亡或開選單時不記錄按鍵（不然重生會立刻發射）。
- 滑鼠鎖定：起飛和關閉選單時自動鎖定（`Input.capture`）。按 Esc 之後瀏覽器約一秒內會拒絕再鎖定，所以被拒絕要再試幾次（`lockRefused`），這段時間飛機直飛；只有點了畫面也從來沒成功過（內嵌網頁）才改用游標瞄準。測試裡 `Input.autoLock` 是關的。
- 自由視角在 `Input.look`／`updateLook`（每幀在 `CAM.update` 之前執行）：視線方向固定在世界座標，鎖定中會跟著目標走；滑鼠、手機拖曳（`#lookArea`）、R 和「頭瞄」鈕共用同一套。`CAM.place` 同時算一般視角（`nq`／`np`）和轉頭視角（`fq`／`fo`），用 `mix` 混合；座艙視角的頭是相對機身的 `head`。
- （手機版停用中）手機（有 touch events 的瀏覽器）的搖桿、轉頭區和按鈕用 touch events，不用 pointer events。搖桿和轉頭區看「哪根手指是按在這一區上的」（`Touch.target`），每個事件都重新檢查還在螢幕上的手指，沒有手指就放開。**手指的 `identifier` 只能拿來比對是不是同一根，不能判斷正負或大小**：iPhone 會一直往上加，加到溢位變成負數（以前用 -1 代表沒有手指、只認 `>= 0`，搖桿在那些手機上完全不動）。
- （手機版停用中）手機版面由 `UI.fit()` 調整：右側按鈕（`#pad`）在矮的螢幕上會縮小，避開上方的列；HUD 的高度數字留在按鈕左邊（`UI.pad`）；iPhone 的 Chrome 橫放時網頁本來就避開瀏海，卻還是回報瀏海寬度，所以要把 `--l`／`--r` 設成 0。
- 滾輪換彈：每個捲動手勢（停 250 毫秒算結束）換一次，任何捲動量都算（Firefox 用行、macOS 和觸控板一開始很小）。

## 精細模型
- 有精細模型的：F-16、F-22（自製）、F-15E、F-14（自製）、Su-27、Su-30、颱風、陣風、幻象 2000、經國號（自製）、MiG-21、P-51、噴火、Bf 109，加上飛彈庫 `models/missiles.bin`；自製的三架見下面「自己用 Blender 做的模型」。零戰只有程式模型（依三視圖做的，機徽用塗裝的 `marks`）。其他機型的程式模型都還留著，下載中或載不到精細模型時用；F-14 和 F-22 的塗裝（`23_skins` 的 `special`）刻意跟精細模型一樣，換上去時才不會突兀。
- 載入在 `src/22_hd.js`（`HD_IDS`、作者標示 `HD_CREDIT`、飛彈對應 `MSL_HD`）。畫質「流暢」只載入靠得夠近的機型，貼圖減半。檔案載不到（Artifact 版）或網址加 `?lowpoly` 時，全部改用細緻版的程式模型（`HD.fallback`）。
- 環境遮蔽和塗裝凹凸都是載入後在玩家的顯示卡上算的，模型檔本身不動（F-15E 的授權不允許改作）。
- `.bin`（SDM1）格式：`'SDM1'` + u32 標頭長度 + JSON 標頭 + 頂點（每個 16 bytes：int16×3 位置、int16 飛彈槽、int8×3 法線、uint8 骨骼、uint16×2 UV）+ 索引 + WebP 貼圖。標頭的 `meta` 有 `bones`（舵面、F-14 後掠翼、螺旋槳、F-22 艙門的鉸鏈；最多 19 個，數量是 `10_gl` 的 `BONES`）、`flames`、`tips`、`stores`、`props`、`accY`。
- 飛彈槽：雷達彈 1–20、紅外線彈 21–40，著色器依已發射的數量把掛架上的飛彈藏起來。
- 轉檔工具在 `tools/hd/`。原始 GLB **不在 repo**（檔案太大）。要重轉時：
  1. 把使用者提供的檔案放到 `tools/hd/src/<id>.glb`（id：f16、f15、su27、su30、typhoon、rafale、m2000、mig21、p51、spit、bf109），飛彈放到 `tools/hd/msl/`（`aim120.glb`、`nato_pack.glb`、`rus_pack.glb`、`pack2.glb` = 飛彈與炸彈模型包）。
  2. 編譯 `tools/hd/msimp`（作法寫在 `msimp.cpp` 第一段註解，需要 meshoptimizer 原始碼）。
  3. 改過程式模型先跑 `node tools/hd/procmeta.js`（重算 `procmeta.json`：尾焰、翼尖位置），再執行 `python3 tools/hd/build_hd.py <id>`。每架的設定在 `build_hd.py` 的 `CFG`：轉向、要移除的零件、掛架位置、可動零件（`node`／`cbox`／`tbox` 選取，`hide` 是繪製時收起的零件）、手動尾焰位置 `flames`。
  4. 飛彈：只有模型包 2 的原始檔在手上，用 `python3 tools/hd/build_msl.py --append <key…>` 把新飛彈加進現有的 `missiles.bin`（不要整個重建，前三個來源檔不在）。
- 授權：README 有作者與授權表。新增模型要同時更新 README 和 `HD_CREDIT`（飛彈是 `MSL_CREDIT`）。標示 NC 的不可商用；SA 的改作檔同授權釋出。**F-15E 是 CC BY-ND（禁止改作）**：只能做格式轉換，不可減面、不可刪零件（不要用 `target`、`rm_*`、`glb_drop`），用不到的外掛用 `hide` 骨頭在繪製時收起。

### 自己用 Blender 做的模型：經國號（`tools/hd/idf/`）、F-14A（`tools/hd/f14/`）、F-22A（`tools/hd/f22/`）
- 使用者 2026-12 要求「自己用 blender 把經國號打磨得跟其他飛機一樣精細」，之後 F-14 和 F-22 也一樣（「有點不夠真實的感覺」）。參考圖是使用者給的三視圖、藍圖、照片和模型廠的 CAD 圖（只當參考，圖和廠商標誌都不進 repo）。
- 全部是程式。每架一個資料夾：`shape.py` 尺寸與剖面、`airframe.py` 機身機翼尾翼進氣道噴口、`details.py` 座艙掛架天線等小零件、`paint.py` 2048 貼圖（迷彩、面板線、鉚釘、髒污、機徽、機號、標示；經國號兩張、F-14 和 F-22 三張）、`make.py` 組裝並輸出 `tools/hd/src/<id>.glb`。
- 共用工具在 `tools/hd/kit/`：`geom.py` 曲面（`loft`、`Patch`、`both` 左右對稱）、`bits.py` 管子方塊薄片、`crew.py` 彈射椅和飛行員、`coat.py` 畫貼圖（`Chart`：畫在展開的曲面上；`Chart.find` 找曲面上某個高度或寬度的位置，面板線才會筆直）、`forge.py` 檢查、拍照、輸出。要再做別的飛機就照 `f14/` 開一個新資料夾。
- 安裝：`pip install bpy`（把 Blender 當成 Python 模組，需要它指定的 Python 版本）、`pip install opencv-python-headless scipy contourpy pillow`、`apt-get install -y fonts-arphic-ukai`（經國號機頭「經國」的楷體，沒有會改用其他中文字型）。
- 改完重做（約 10–20 秒，F-14 改過 `shape.py` 後第一次約 1 分鐘）：`python3 tools/hd/<id>/make.py` → `python3 tools/hd/build_hd.py <id>` → `python3 build.py`。先看圖：`python3 tools/hd/<id>/make.py --view 檔名前綴 名稱:方位,仰角,距離 …`（說明在 `idf/make.py` 開頭，`--clay` 只看形狀、背面是紅色）；`--check` 找裡外相反的面，`strip_end`、`end`、`fan` 和 F-22 彈艙的 `front`、`back`、`partition`、`frame`、`sbay_e` 會被列出來是誤判。
- 座標：建模用公尺，x 右、y 上、z 向後，原點在雷達罩尖端。遊戲座標：經國號 =（建模座標 − [0, 0.1003, 6.778]）× 0.9987；F-14 = 建模座標 − [0, 0.2115, 9.7564]（模型總長 19.57 公尺，寫在 `frame.py` 的 `LEN`，改了機頭或機尾的長度要一起改）；F-22 = 建模座標 − [0, 0.044, 9.838]。`build_hd.py` 的 `CFG` 有掛架、噴口、可動零件、玩家顏色的高度 `band`；`q` 是 WebP 品質（省略是預設值）。座艙眼睛位置 `EYE` 要跟座艙罩一起看。
- F-14：機翼以後掠 20° 建模（`rest=20`），轉軸在 `CFG['f14']`；翼根藏在機身的縫裡，後掠到 68° 也不會露出缺口，改翼根或手套要兩個角度都看。垂尾頂端 0.345 公尺是玩家顏色。雙座機往後看時，自己的機身在眼睛周圍不畫（`Cockpit.cut`），`COCK.f14.back` 讓這個範圍停在後座雷達官前面。
- F-22：多一個 `bays.py`（彈艙內部、艙門、掛架、側彈艙伸出的發射架；直接執行會印出鉸鏈的位置，填進 `CFG['f22']` 的 `door(…)`），`make.py --open` 拍艙門打開的樣子。模型是關著門建的；艙門比開口大 1.2 公釐，艙門邊緣和開口邊緣都塗深色（`seal`），關上時才不會露出白線。機身各曲面的邊緣取樣不同會有細縫，`forge` 的 `seams`（`tol`，F-22 用 9 公釐）會把落單的點接到旁邊的邊上。飛彈位置、艙門和飛彈所屬的彈艙都在 `CFG['f22']`。

## 宣傳片（`tools/film/`）
- 使用者 2026-12-23 要求：「運用電影的拍攝方法，裡面放一些遊戲的實機畫面，畫面要看起來非常震撼，多一點經國號的畫面，還有今天的 f14、f22 可以多多展示」。成品 90 秒、1920 × 1080（畫面是 2.39:1 寬銀幕）、每秒 24 格，直接把檔案交給使用者。**影片檔不進 repo**，這裡只放程式，要重拍、換字幕或改順序時用。
- 原理：把測試頁的時鐘停住，一格一格算。每格把快門打開時的 8–36 個瞬間在線性光裡相加（動態模糊、平滑邊緣），再加景深和寬銀幕鏡頭的橫向光條，最後走遊戲自己的 `Post`，所以畫面就是遊戲引擎本身。
- 檔案：`shots.js` 分鏡（每個鏡頭的航線、攝影機、發生的事）；`film.js` 攝影組；`shoot.py` 開瀏覽器拍（`look` 單格、`draft` 小尺寸預覽、`film` 正式、`notes` 記下每架飛機和飛彈相對攝影機的位置給音效用、`turns` 列出飛機和鏡頭突然轉動的地方）；`cut.py` 剪接順序 `CUT`、字幕、調色、輸出；`score.py` 配樂；`sound.py` 音效和混音；`big.sh` 把自製三架做成 4096 貼圖（只給特寫用，不進遊戲）。
- 重做的順序（先開 8765 伺服器，`$O` 是暫存資料夾）：`sh tools/film/big.sh $O/models` → `shoot.py draft <鏡頭…> -o $O`、`shoot.py notes <鏡頭…> -o $O` → `FILM_MODELS=$O/models shoot.py film <鏡頭…> -j 4 -o $O`（沒有顯示卡要一個多小時，每個視窗約 2 GB 記憶體；中斷後再執行一次會從下一格接著算，所以只想重拍後半段時，把前面的畫格用 `ffmpeg -c copy -frames:v N` 存成 `film/<鏡頭>.mkv.part0.mkv` 就好）→ `score.py $O/audio`、`sound.py $O` → `cut.py $O stills 100,500` 先看幾格 → `cut.py $O reel` → `cut.py $O poster $O/cover.jpg away 40`（影片封面，沒有的話檔案縮圖是黑的）→ `cut.py $O print 檔名.mp4`（`CRF`、`SCALE` 環境變數調大小）。
- 雲在順光（背對太陽）時看起來很平、像塑膠，逆光或側光才好看：找場景用 `shoot.py try <鏡頭>@秒數 "x,y,z,航向" …` 一次比較好幾個地點（黃昏的太陽在 152°）。離鏡頭很近的熱焰彈煙帶會變成一片片硬邊的白色，不要讓它飛過鏡頭旁邊。
- 飛機的姿態跟著航線算（過載越大機頭越抬），所以航線的速度或彎度只要突然改變，機頭就會在一格內彈一下，單張照片看不出來。用 `ease`（加速度也連續）或 `F.track`，改完跑 `shoot.py turns <鏡頭…>`，應該印出 `smooth`（爆炸的震動除外）。
- 火花很多而且從鏡頭旁飛過時加 `comet`（畫成一條線，不然會像梳子）；長焦鏡頭的背景雲會有一圈圈細線，用淺景深（`focus`、`blur`）蓋掉。
- `tick` 每格會被呼叫 8–36 次，連續噴出的粒子要用 `rain(F, 名稱, 每秒幾個, d, …)`，不能每次呼叫就放一個，不然算得越細煙霧越濃，把後面的景色都蓋住。煙從鏡頭前掠過會一格亮一格暗，要在飄過來之前讓它淡掉（例如 `S.bays`）。
- 每一拍 12 格（120 BPM）：鏡頭長度維持 12 的倍數，配樂的重拍才會和爆炸、發射、換鏡頭對在一起；改了順序或長度，`score.py` 裡的拍數也要一起改。
- 授權：片中只用自製的三架和 CC BY 的模型（不用 NC、ND 的），片尾有作者標示；換了出場的機型要一起改 `cut.py` 的片尾。

## 連機
- `src/70_net.js`（`PROTO = 5`）和 `src/68_webnet.js`。改了封包格式要把 `PROTO` 加一，避免新舊版本混在同一個房間。
- 機型用 `AC_DEFS` 的順序編號傳送，增刪機型也要把 `PROTO` 加一。
- MQTT 主題前綴 `skydogfight/v5/`（跟著 `PROTO` 改）；邀請連結是網址後面的 `#房間代碼`；網址參數 `?nop2p` 只走伺服器轉送，`?mqtt=wss://…` 換伺服器。
- 房主是在房間待最久的人，負責 AI 和規則，離開時自動交接。
