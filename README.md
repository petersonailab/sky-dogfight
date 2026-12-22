# 蒼穹纏鬥 Sky Dogfight

瀏覽器打開就能玩的多人空戰遊戲。挑一架真實戰機，把邀請連結傳給同學，一起在 20 × 20 公里的雲海上空纏鬥。

**▶ 開始遊戲：https://petersonailab.github.io/sky-dogfight/**

## 跟同學連機

1. 打開上面的網址，選「聯機對戰」，挑好戰機按「起飛」，會自動開一間房間。
2. 按畫面左上的「邀請」（或在選單按「複製邀請連結」），把連結傳給同學。
3. 同學點開連結，房間代碼會自動帶入，選好戰機按「起飛」就進到同一場。

- 房主是在房間待最久的人，可以在選單裡加 AI 僚機、改模式（個人混戰／紅藍對抗）、時代和擊落數。
- 連線先透過公開的 MQTT 伺服器配對，接著盡量改成玩家之間 WebRTC 直連。直連不成（有些學校或公司網路會擋）就繼續由伺服器轉送，一樣能玩，只是延遲高一點。左上角會顯示「直連」或「轉送」和延遲。
- 完全連不上多人伺服器時，換個網路或開手機熱點再試。單人練習不需要網路。

## 操作

| 按鍵 | 功能 |
|---|---|
| 滑鼠 | 指向哪裡，飛機就轉向哪裡（點畫面鎖定游標，Esc 放開） |
| 左鍵／F | 機砲 |
| 空白鍵 | 發射飛彈：把目標放進準星外的虛線圈，鎖定完成（紅色菱形）再發射 |
| 右鍵（按住） | 頭瞄自由視角：滑鼠改成轉頭，飛機照原方向飛，看向敵機就能鎖定 |
| R（按住） | 頭自動轉向最近的敵機並一直跟著它，同樣可以鎖定 |
| Q／滾輪 | 切換雷達彈（遠）和紅外線彈（近） |
| E | 熱焰彈：按一次在 1.6 秒內往兩側灑出一整排（電腦 48 發、手機 24 發），冷卻 1.5 秒 |
| W／S | 油門加減；按住 Shift 開後燃器（燃料用完要等回充） |
| 方向鍵 | 直接操縱：↑↓ 俯仰（↓ 拉起）、←→ 滾轉；A／D 方向舵 |
| V／C | 切換座艙視角／按住看後方（出擊時的視角可以在「設定」裡選） |
| Tab | 計分板；Esc 或 P 叫出選單 |
| 手機 | 左半邊拖曳當搖桿，右邊按鈕開火；「頭瞄」鈕看向最近的敵機（再按一次回正），在右半邊空白處拖曳可以自由轉頭；「視角」鈕切換座艙。建議橫放 |

### 頭瞄（頭盔瞄準系統）

每架飛機都能用，機外視角和座艙視角都可以。按住右鍵（或 R、手機的「頭瞄」鈕）後，鎖定用的虛線圈會跟著視線走，不必把機頭對準敵機：

1. 看向敵機，把它放進虛線圈。鎖定需要的時間和距離跟平常一樣，鎖定期間視線會自動跟著目標。
2. 出現紅色菱形（LOCK）後按空白鍵發射。飛彈離開掛架後會先快速轉向目標，再加速飛過去。
3. 放開右鍵後，鎖定會再保留 3 秒，可以先看回前方再發射。

- 圈下面的 `HMS 40°/45°` 是「目前離機頭幾度／最多幾度」，超過會變成黃色。紅外線彈依飛彈不同：IRIS-T 90°、R-73 75°、MICA IR 60°，其他 45°；雷達彈要靠雷達，只到該機的雷達掃描角度（多數是 33°，F-14A 有 49°）。
- 用頭瞄直接看著的敵機，5 公里內都看得到，不受雷達掃描範圍限制。
- 二戰機沒有飛彈可以鎖定，但一樣能自由轉頭、跟著敵機看，座艙裡也會顯示速度和高度。
- AI 飛行員不會用頭瞄。

### 躲飛彈

飛彈又快又會轉彎，只是亂轉很難躲掉，有兩個辦法：

- **三九機動**（適合遠處來的飛彈）：轉彎讓飛彈落在你的正左或正右（9 點或 3 點鐘方向，誤差 30° 以內），維持約 0.4 秒，飛彈就會脫鎖。飛彈來襲時畫面中央會出現提示：紅箭頭是飛彈的方向（上面代表正前方），讓它進入左右兩邊的綠色弧線就對了。飛彈本來就在斜前方或斜後方時，大約 4～5 公里外來得及；在正前方或正後方時要大約 7 公里外。
- **熱焰彈**（近距離也有用）：飛彈在 3.5 公里內時，每放一次有一次機會把它騙走，機率看飛彈（見下面的表）。

飛彈追丟時會顯示「飛彈脫鎖」。連線時對手也能這樣躲你的飛彈；AI 飛行員不會三九機動，只會放熱焰彈。

## 畫面與介面

- **天空和海**：依大氣散射計算的真實天空、可以穿進去的立體雲、會反光和映出雲影的海面。每一回合換一個時段（午後、黃昏、正午、清晨），同一場的玩家看到的天空和雲完全相同。
- **飛機**：金屬、烤漆、玻璃分開打光，有自身陰影、後燃器照亮機尾、大過載時翼尖和翼面會拉出凝結雲，高空有凝結尾。
- **抬頭顯示器**：左邊空速、右邊高度、上面航向，中間是俯仰梯和航跡標記。鎖定目標後右側會出現射程尺（刻度是最大射程和不可逃逸區），進入射程閃 SHOOT。機砲射程內會出現漏斗線和提前量準星。
- **儀表**：左下 HSD（12 公里範圍的俯視圖）和 RWR（誰的雷達照著你、飛彈從哪來），右下是掛載和發動機。二戰機改成反射瞄準具和指針儀表。
- **座艙**：每架飛機都有 3D 座艙，儀表和顯示器都是即時運作的。
- **畫質**：「設定」裡有流暢／標準／精緻三級。畫面不順時會自動調整解析度，還是不夠快會自動降一級。

## 戰機數值

速度單位 km/h。

| 戰機 | 生命 | 極速（後燃／一般） | 最佳轉向 | 滾轉 | 雷達 | 後燃器 | 飛彈 |
|---|---|---|---|---|---|---|---|
| F-16V 毒蛇 | 174 | 1388／826 | 41°/s @738 | 240°/s | 12 km ±33° | 14.4 s | 4× AIM-120、2× AIM-9M |
| F-22A 猛禽 | 297 | 1510／1361 | 40°/s @810 | 180°/s | 12 km ±33° | 18.0 s | 6× AIM-120、2× AIM-9M |
| F-15E 打擊鷹 | 296 | 1552／987 | 36°/s @882 | 190°/s | 12 km ±33° | 18.4 s | 6× AIM-7、4× AIM-9M |
| F-14A 雄貓 | 251 | 1240／739 | 36°/s @666 | 180°/s | 12 km ±49° | 18.0 s | 4× AIM-54、4× AIM-9M |
| Su-27 側衛 | 297 | 1496／947 | 37°/s @846 | 180°/s | 12 km ±33° | 17.3 s | 4× R-27R、4× R-73 |
| Su-30 側衛-C | 296 | 1456／927 | 36°/s @828 | 180°/s | 12 km ±33° | 18.0 s | 6× R-77、4× R-73 |
| 颱風戰鬥機 | 232 | 1510／1240 | 40°/s @738 | 190°/s | 12 km ±39° | 16.8 s | 4× Meteor、4× IRIS-T |
| 陣風 F3-R | 204 | 1389／1230 | 40°/s @792 | 230°/s | 12 km ±33° | 15.6 s | 8× MICA IR |
| 幻象 2000-5 | 223 | 1509／907 | 40°/s @810 | 175°/s | 12 km ±33° | 14.4 s | 4× Super 530D、4× R.550 Magic 2 |
| F-CK-1 經國號 | 200 | 1400／826 | 41°/s @738 | 240°/s | 12 km ±33° | 14.4 s | 4× AIM-120、2× AIM-9M |
| MiG-21bis 魚床\* | 165 | 1420／790 | 34°/s @760 | 200°/s | 12 km ±30° | 12.0 s | 2× R-3R、2× R-60M |

| 飛彈 | 類型 | 鎖定距離 | 傷害 | 鎖定時間 | 極速 | 轉向 | 加速時間 | 被熱焰彈騙走 |
|---|---|---|---|---|---|---|---|---|
| AIM-120C-5 | 雷達 | 11.5 km | 140 | 1.5 s | M7.4 | 114°/s | 1.0 s | 50% |
| AIM-54C Phoenix | 雷達 | 11.5 km | 180 | 1.5 s | M8.7 | 101°/s | 2.0 s | 50% |
| Meteor | 雷達 | 11.5 km | 180 | 1.5 s | M7.4 | 108°/s | 0.7 s | 50% |
| R-27R | 雷達 | 11.5 km | 149 | 1.0 s | M6.5 | 114°/s | 0.9 s | 50% |
| R-77 Adder | 雷達 | 11.5 km | 140 | 1.6 s | M7.0 | 133°/s | 0.9 s | 50% |
| AIM-7M Sparrow | 雷達 | 11.5 km | 162 | 1.0 s | M7.0 | 101°/s | 0.8 s | 50% |
| Super 530D | 雷達 | 11.5 km | 167 | 0.6 s | M8.0 | 108°/s | 0.7 s | 50% |
| R-3R\* | 雷達 | 11.5 km | 125 | 1.2 s | M4.7 | 84°/s | 0.7 s | 50% |
| MICA IR | 紅外線（中程） | 11.5 km | 152 | 1.1 s（2 km）～2.0 s（7 km 以上） | M7.5 | 133°/s | 0.8 s | 30% |
| AIM-9M | 紅外線 | 5 km | 132（F-15E 是 121） | 1.3 s | M5.5 | 108°/s | 0.9 s | 55% |
| IRIS-T | 紅外線 | 5 km | 131 | 1.3 s | M6.0 | 133°/s | 0.8 s | 30% |
| R-73 | 紅外線 | 5 km | 132 | 1.3 s | M5.5 | 145°/s | 0.8 s | 55% |
| R.550 Magic 2 | 紅外線 | 5 km | 140 | 1.3 s | M6.0 | 114°/s | 0.7 s | 55% |
| R-60M\* | 紅外線 | 5 km | 118 | 1.2 s | M5.5 | 108°/s | 0.8 s | 85% |

這個遊戲的飛彈刻意做得又快又會轉彎，躲不掉的時候要靠熱焰彈。鎖定距離、傷害、鎖定時間是遊戲自訂的（\* 是估計值）。飛彈之間誰比較快、誰比較靈活，參考 War Thunder 的玩家整理表 [Guided weaponry data (in-game values)](https://docs.google.com/spreadsheets/d/1SsOpw9LAKOs0V5FBnv1VqAlu3OssmX7DJaaVAUREw78/edit)，再全部大幅加成。Meteor 不在那份表上，用遊戲自訂的數值加成。

| 機砲（會過熱） | 每秒發數 | 每秒傷害 | 連射到過熱 | 散熱 | 過熱後冷卻 | 彈速 |
|---|---|---|---|---|---|---|
| GIAT 30（陣風） | 24 | 365 | 2.55 s | 21%/s | 4.76 s | 5040 km/h |
| GSh-30-1（Su-30） | 18 | 322 | 3.45 s | 21%/s | 4.76 s | 4140 km/h |
| M61A1（F-15E） | 60（轉速 0.8 s 到全速） | 511 | 5.98 s | 16%/s | 6.25 s | 5580 km/h |

其他戰機的機砲沿用彈藥制：彈藥用完要停火一下才會慢慢補回。

\* MiG-21bis 和四架二戰螺旋槳機（P-51D、噴火、零戰、Bf 109）的數值，以及 R-3R、R-60M 的傷害和鎖定時間，是估計值。

### 規則重點

- 戰區是 20 × 20 公里的開放天空，底下只有海面；飛出邊界超過 6 秒算脫離戰區。
- 要先偵測到敵機才能鎖定：3 km 內靠目視全向發現，更遠要在雷達距離（噴射機都是 12 km）內、而且在機頭前方的掃描角裡。
- 飛彈進入爆炸半徑就造成表上的傷害；雷達彈和紅外線彈各每 7 秒補回 1 枚。
- 熱焰彈冷卻 1.5 秒（所有噴射機，包括新的三架）。
- 陣風、Su-30、F-15E 的機砲沒有彈藥上限，但連續射擊會過熱，畫面下方會顯示溫度；過熱要等冷卻完才能再開火。
- 熱焰彈有機會騙走來襲飛彈，紅外線彈比雷達彈容易被騙。
- 後燃器燃料用完會鎖住，回充到 25% 才能再開。

## 3D 模型來源

十三架戰機和飛彈使用 Sketchfab 上的精細模型（轉成遊戲格式放在 `models/`）。經國號和零戰是依三視圖重做的程式模型。

| 戰機 | 模型 | 作者 | 授權 |
|---|---|---|---|
| F-16 | [F16-C Falcon](https://sketchfab.com/3d-models/f16-c-falcon-4bc2ff75dc584af2afd0aa6bd8b79015) | Carlos.Maciel | CC BY 4.0 |
| F-22 | [Lockheed Martin F-22 "Raptor"](https://sketchfab.com/3d-models/lockheed-martin-f-22-raptor-7e7b3c372e374dda98e70208d09cfdcf) | andertan | CC BY 4.0 |
| F-15E | [McDonnell Douglas F-15 Strike Eagle](https://sketchfab.com/3d-models/mcdonnell-douglas-f-15-strike-eagle-b7bf2e523aee40f9b048c9f7863fedc8) | andertan | CC BY-ND 4.0 |
| F-14 | [F14](https://sketchfab.com/3d-models/f14-af915a32b088402f8b22e31f93af09af) | manilov.ap | CC BY 4.0 |
| Su-27 | [Sukhoi Su-27M (USSR)](https://sketchfab.com/3d-models/sukhoi-su-27m-ussr-af788ebfb576454ca5eaac2313a30e5b) | 42manako | CC BY-NC 4.0 |
| Su-30 | [Sukhoi Su-30 flanker c](https://sketchfab.com/3d-models/sukhoi-su-30-flanker-c-92ca062c90fd45ffb6ce8144dc46004a) | andertan | CC BY 4.0 |
| 颱風 | [Eurofighter Typhoon - Fighter Jet - Free](https://sketchfab.com/3d-models/eurofighter-typhoon-fighter-jet-free-992bcc8987964ca09d55410330aa8579) | bohmerang | CC BY-NC-SA 4.0 |
| 陣風 | [Dassault Rafale](https://sketchfab.com/3d-models/dassault-rafale-fabb8472bc2e413282c80406b13ff1a7) | andertan | CC BY 4.0 |
| 幻象 2000 | [Mirage 2000-5F](https://sketchfab.com/3d-models/mirage-2000-5f-3894c147f6474d5eb6308b8d2724a914) | Jeyhun1985 | CC BY 4.0 |
| MiG-21 | [1972 MiG-21bis](https://sketchfab.com/3d-models/1972-mig-21bis-0fdbda95ec1a4121863fff5065c2fc51) | OUTPISTON | CC BY-NC-SA 4.0 |
| P-51D | [P-51 Mustang](https://sketchfab.com/3d-models/p-51-mustang-4250635c2df54edc8c29f532bc5bac3b) | ACshibu | CC BY-NC 4.0 |
| 噴火 Mk IX | [Isn'treal Spitfire Mk.IX (CW) (War Thunder)](https://sketchfab.com/3d-models/isntreal-spitfire-mkix-cw-war-thunder-eeb9f43ee3e243e4b1359ef544d45a53) | KojfDiscord | CC BY 4.0 |
| Bf 109 | [BF 109 F-2 Messerschmitt](https://sketchfab.com/3d-models/bf-109-f-2-messerschmitt-e48914913f2140158bee87495916d64e) | GRIP420 | CC BY 4.0 |

| 飛彈 | 模型 | 作者 | 授權 |
|---|---|---|---|
| AIM-120、MICA IR† | [AIM-120C AMRAAM](https://sketchfab.com/3d-models/aim-120c-amraam-838fa923340a4d108e05c99bf0146ff6) | Jeyhun1985 | CC BY 4.0 |
| AIM-9M、IRIS-T†、AIM-54、Super 530D、Meteor†、R-3R†、Magic† | [Missiles](https://sketchfab.com/3d-models/missiles-37899978144a45d0bd03c3538957b145)（AIM-9L、AIM-54C、Super R.530D、AIM-120D） | Civorsky | CC BY 4.0 |
| R-27R、R-73、R-60† | [Russian weapon pack](https://sketchfab.com/3d-models/russian-weapon-pack-af00b7135a184ecfb2812a0e54458a8a) | Rhine_Lab_Muelsyse | CC BY 4.0 |
| AIM-7、AIM-9M（F-15E）、R-77 | [Missile & Bomb Collection - Fighter Jets - Free](https://sketchfab.com/3d-models/missile-bomb-collection-fighter-jets-free-d203b678424a43568703bf85ba680f47) | bohmerang | CC BY-NC-SA 4.0 |

† 沒有專屬模型的飛彈用外型相近的代替：IRIS-T、Magic、R-3R 用 AIM-9L，Meteor 用改成淺灰色的 AIM-120D，R-60 用縮小的 R-73，MICA IR 用縮成 3.1 公尺的 AIM-120C。

- 修改內容（F-15E 除外，見下方）：轉正方向與比例、移除起落架、火箭與部分座艙內裝、MiG-21 拿掉翼下副油箱、幻象的 MICA 換成遊戲裡的 Super 530D、減面、貼圖縮小並轉成 WebP、舵面與螺旋槳拆成可動零件、機尾頂端改成玩家顏色。
- 標示 NC 的模型不可用於商業用途；標示 SA 的模型，改作後的檔案（`models/typhoon.bin`、`models/mig21.bin`，以及 `models/missiles.bin` 裡的 AIM-7、AIM-9、R-77）同樣以 CC BY-NC-SA 4.0 釋出。
- F-15E 模型是 CC BY-ND 4.0（禁止改作）：只做檔案格式轉換（座標轉正、縮放到實機長度、貼圖轉成 WebP），沒有減面、也沒有刪掉任何零件；遊戲用不到的炸彈、副油箱和模型自帶的飛彈是在繪製時收起來，模型檔裡仍完整保留（水平尾翼和副翼的轉動、垂尾頂端改成玩家顏色、光影和環境遮蔽，也都是在玩家的電腦上繪製時才算的）。
- 網址加 `?lowpoly` 會全部改用程式產生的模型（不下載模型檔）。

## 技術說明

- 遊戲本體是單一 `index.html`：自製 WebGL2 繪圖引擎、合成音效，不需要安裝任何東西；天空、雲、海浪、座艙、塗裝全部由程式即時產生。精細模型放在 `models/`，載入前先用簡易模型，載不到時改用程式產生的細緻模型。不支援 WebGL2 或浮點貼圖的舊裝置會自動改用簡化的畫法（也可以在網址加 `?gl1` 強制使用）。原始碼在 `src/`，執行 `python3 build.py` 會重新產生 `index.html`；`tools/hd/` 是把 GLB 轉成 `models/*.bin` 的轉檔程式。
- 連線：公開的 MQTT over WSS 伺服器（[EMQX](https://www.emqx.com/mqtt/public-mqtt5-broker)、[HiveMQ](https://www.mqtt-dashboard.com/)）負責配對和轉送，WebRTC DataChannel 負責直連。公開伺服器上的訊息別人也看得到，呼號不要放個人資料。
- 進階：網址加 `?nop2p` 只用伺服器轉送；加 `?mqtt=wss://你的伺服器/mqtt` 改用自己的 MQTT 伺服器（可用逗號放多個）。
