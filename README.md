中文｜[English](README.en.md)

# Live2D 角色製作工具包

從一張立繪做出會眨眼、轉頭、頭髮會擺動的 Live2D 模型，不需要 Cubism Editor。

<img src="examples/hazel/demo.gif" alt="拆開的部件組成範例角色 Hazel，接著轉頭、說話、歪頭笑" width="360">

上面是範例角色 Hazel：22 個拆開的部件組成模型後，就能轉頭、說話和歪頭笑。組合的過程是為了展示另外剪輯的。

## 適合誰

這不是 Live2D 官方的製作流程。官方做法是把角色分層畫好，再用 Cubism Editor 一個一個設定動作。這裡改用 AI 拆圖，再自動產生動作，門檻比較低，但細緻程度和可以調整的地方通常不如手工製作。

適合想自己做一個角色試試看的人。要接案、商用或做大幅度動作，建議走官方流程。

## 流程

1. 用網頁版 Gemini 的「任務」模式，搭配 Google 雲端硬碟，把立繪拆成一張張部件圖。也可以用其他生圖 AI
2. 用這裡的 `kit.py` 整理、檢查、疊成分層 PSD，並和原圖比對
3. 用免費開源的 [PSD2Live](https://github.com/tsunehimatoi/psd2live) 產生模型
4. 用免費開源的 [p2l-player](https://github.com/tsunehimatoi/p2l-player) 播放。也可以匯出 `.moc3` 給 VTube Studio 用，但這條路我們還沒實際測過

## 怎麼和 Gemini 合作

拆圖時，圖片都透過 Google 雲端硬碟交換，不用每次重新上傳：

1. 把原圖放進 Google 雲端硬碟，複製原圖和資料夾的連結
2. 打開網頁版 Gemini，開新對話，切換成「任務」，模型選 **Neon**（沒有就用預設的）
3. 貼上提示詞和連結。Gemini 會自己讀原圖，用 Nano Banana 3 畫出部件，再存回雲端
4. 下載後檢查。畫錯就在同一個對話說清楚要改哪裡，一次只改一件事；改兩次還不對，就開新對話重來

完整的提示詞、使用條件，以及不用雲端硬碟的做法，見[拆圖提示詞](prompts/split_parts.md)。

## 安裝

需要 Python 3.11。在這個頁面按綠色的 **Code** 按鈕，選 **Download ZIP**，下載後解壓縮。會用 Git 的話，也可以執行：

```
git clone https://github.com/zhjk217/live2d-starter-kit.git
```

接著在專案資料夾裡執行：

```
python -m pip install -r requirements.txt
```

再到 [PSD2Live 下載頁](https://github.com/tsunehimatoi/psd2live/releases) 下載你的系統適用的版本。

## 先用範例跑一次

```
python kit.py build examples/hazel
```

看到「已產生 examples/hazel/out/character.psd，共 22 層」就成功了。和原圖會差 5% 左右，因為部件是 AI 重畫的，線條會有一點不同。

用 PSD2Live 開啟這個 PSD，一直按 **Next**，最後按 **Finish**，就會看到自動產生的模型。詳細步驟見[製作教學第 6 步](docs/tutorial.md)。

## 做自己的角色

照 [製作教學](docs/tutorial.md) 一步一步做。拆圖的提示詞在 [prompts/split_parts.md](prompts/split_parts.md)，卡住時看 [常見問題](docs/faq.md)。

## 指令

| 指令 | 用途 |
|---|---|
| `python kit.py key 資料夾` | 把 `raw/` 裡的圖縮放成原圖大小，存進 `parts/`。透明背景會保留，洋紅底會去掉 |
| `python kit.py init 資料夾` | 依檔名猜圖層順序，產生 `layers.json` |
| `python kit.py check 資料夾` | 檢查 PNG：大小、透明背景、左右有沒有相反 |
| `python kit.py build 資料夾` | 檢查後產生 PSD，並和原圖比對 |

修圖用的指令會改 `parts/` 裡的圖，改之前的檔案會備份到 `backup/`（`backhair` 只會產生一張新圖）：

| 指令 | 用途 |
|---|---|
| `python kit.py align 資料夾` | 把位置跑掉的部件移回原圖的位置。眉毛、眼睛、鼻子、嘴巴太小，通常看不出來，要自己對 |
| `python kit.py straighten 資料夾` | 頭歪的時候，把原圖和所有部件一起轉正 |
| `python kit.py backhair 資料夾` | 產生 `back_hair_visible.png`，只剩原圖上看得見的後髮，拿去請 AI 補完整 |
| `python kit.py eyes 資料夾` | 眼珠和原圖差太多時，用原圖看得見的部分重做。被遮住的地方會補上旁邊的顏色，瞳孔和花紋補不回來，修完要放大檢查 |

`straighten` 會看兩隻眼睛自動量角度，也可以自己指定，例如 `--angle 5`。這四個指令只用一兩個角色測過，跑完請打開圖看一下。使用順序、還原方法和訊息說明，見[進階調整](docs/advanced.md)。

訊息會依系統的語言或地區設定顯示中文或英文，也可以加上 `--lang zh` 或 `--lang en` 指定。

## 已知限制

- 目前只有兩個角色從頭做到完：Hazel 和一個短髮的測試角色。換成別的畫風或髮型，可能會遇到這裡沒寫到的問題。
- VTube Studio 還沒實際測過。
- 轉頭以左右各 30 度為目標，角度越大越容易看到接縫。
- 和主髮束分開的細髮絲，轉頭時可能被壓成一條細線。Hazel 往一邊轉到 30 度時就看得到；上面的動圖只轉到 18 度。
- 嘴巴、眼睛這類小部件，AI 常常要重畫好幾次。

## 致謝

- 模型和播放：[PSD2Live](https://github.com/tsunehimatoi/psd2live)、[p2l-player](https://github.com/tsunehimatoi/p2l-player)
- `kit.py` 使用的套件：[psd-tools](https://github.com/psd-tools/psd-tools)、[Pillow](https://github.com/python-pillow/Pillow)、[NumPy](https://github.com/numpy/numpy)
- 教學裡「好拆的立繪」條件，部分參考 [live2d-halfbody-skill](https://github.com/bellisji233/live2d-halfbody-skill)
- 範例角色 Hazel 的圖是用生圖 AI 產生，再經過修圖

## 授權

- **程式、教學和提示詞**：採 [MIT 授權](LICENSE)，可以自由使用、修改和商用。
- **範例角色 Hazel**（`examples/hazel/`）：採 [CC BY-NC 4.0 授權](examples/hazel/LICENSE)，標示出處後可以非商業使用和修改，不能商用。立繪和部件是用生圖 AI 產生，再經過修圖。

PSD2Live、p2l-player 和生圖服務各有自己的授權。匯出或播放 `.moc3` 時，還要遵守 Live2D 官方的授權條款；這裡沒有附上任何 Live2D 官方檔案。

本專案和 Live2D Inc. 沒有關係。「Live2D」和「Cubism」是 Live2D Inc. 的商標。
