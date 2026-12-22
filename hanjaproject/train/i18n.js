// UI 언어: 한국어 / English / 日本語 / 中文(繁體) / 中文(简体)
// T[key] = [ko, en, ja, zh-Hant, zh-Hans]
const LANGS = [
  ["ko", "한국어"], ["en", "English"], ["ja", "日本語"], ["zh-Hant", "中文(繁體)"], ["zh-Hans", "中文(简体)"],
];
const LI = { "ko": 0, "en": 1, "ja": 2, "zh-Hant": 3, "zh-Hans": 4 };

const T = {
  // 시대(서체) 이름
  st_OBC: ["갑골문", "Oracle-bone", "甲骨文", "甲骨文", "甲骨文"],
  st_BI: ["금문", "Bronze", "金文", "金文", "金文"],
  st_SAC: ["춘추", "Spring and Autumn", "春秋", "春秋", "春秋"],
  st_WSC: ["전국", "Warring States", "戦国", "戰國", "战国"],
  st_SS: ["소전", "Small seal", "小篆", "小篆", "小篆"],
  st_CS: ["예서", "Clerical", "隷書", "隸書", "隶书"],
  st_RUNNING: ["행서", "Running", "行書", "行書", "行书"],
  st_CURSIVE: ["초서", "Cursive", "草書", "草書", "草书"],
  st_FONT: ["현대 해서(폰트)", "Modern regular (font)", "現代楷書(フォント)", "現代楷書(字型)", "现代楷书(字体)"],
  lang_label: ["언어", "Language", "言語", "語言", "语言"],

  // 메인 페이지
  app_name: ["한자 자형 변천 뷰어", "Chinese Character Evolution Viewer", "漢字字形変遷ビューア", "漢字字形演變檢視器", "汉字字形演变查看器"],
  nav_viewer: ["뷰어", "Viewer", "ビューア", "檢視器", "查看器"],
  nav_download: ["다운로드", "Downloads", "ダウンロード", "下載", "下载"],
  nav_train: ["학습 과정", "Training", "学習", "訓練", "训练"],
  h1_viewer: ["한자 자형 변천 뷰어", "Chinese Character Evolution Viewer", "漢字字形変遷ビューア", "漢字字形演變檢視器", "汉字字形演变查看器"],
  h1_download: ["데이터 다운로드 · 수집 현황", "Dataset downloads · collection status", "データのダウンロード・収集状況", "資料下載・收集狀況", "数据下载・收集状况"],
  doc_title: ["EVOBC & 초서체 다운로더 · 자형 변천 뷰어", "EVOBC & Cursive Downloader · Character Evolution Viewer", "EVOBC & 草書ダウンローダー · 字形変遷ビューア", "EVOBC & 草書下載器 · 字形演變檢視器", "EVOBC & 草书下载器 · 字形演变查看器"],
  h1: ["EVOBC & 초서체 다운로더 · 한자 자형 변천 뷰어", "EVOBC & Cursive Downloader · Chinese Character Evolution Viewer", "EVOBC & 草書ダウンローダー · 漢字字形変遷ビューア", "EVOBC & 草書下載器 · 漢字字形演變檢視器", "EVOBC & 草书下载器 · 汉字字形演变查看器"],
  sub_cursive: ["초서/행서:", "Cursive/Running:", "草書/行書:", "草書/行書:", "草书/行书:"],
  sec1: ["1) EVOBC (갑골문 ~ 예서) 다운로드", "1) Download EVOBC (Oracle-bone to Clerical)", "1) EVOBC(甲骨文〜隷書)をダウンロード", "1) 下載 EVOBC(甲骨文~隸書)", "1) 下载 EVOBC(甲骨文~隶书)"],
  ph_target: ["EVOBC Hugging Face ID 또는 URL", "EVOBC Hugging Face ID or URL", "EVOBC の Hugging Face ID または URL", "EVOBC 的 Hugging Face ID 或網址", "EVOBC 的 Hugging Face ID 或网址"],
  btn_dl_evobc: ["EVOBC 다운로드", "Download EVOBC", "EVOBC をダウンロード", "下載 EVOBC", "下载 EVOBC"],
  btn_refresh_links: ["GitHub 링크 새로고침", "Refresh GitHub links", "GitHub リンクを更新", "重新整理 GitHub 連結", "刷新 GitHub 链接"],
  sec2: ["2) 초서체 (草書) 다운로드 — 링크 선택 후 버튼 클릭", "2) Download cursive script (草書) — pick a link, then click the button", "2) 草書データのダウンロード — リンクを選んでボタンをクリック", "2) 下載草書資料 — 選擇連結後按下按鈕", "2) 下载草书数据 — 选择链接后点击按钮"],
  opt_cursive_pick: ["-- 초서체 데이터셋 링크 선택 --", "-- Choose a cursive dataset link --", "-- 草書データセットのリンクを選択 --", "-- 選擇草書資料集連結 --", "-- 选择草书数据集链接 --"],
  ph_cursive: ["선택한 링크가 자동 입력됩니다 (직접 URL/ID 입력도 가능)", "The chosen link is filled in here (you can also type a URL/ID)", "選んだリンクが自動入力されます(URL/ID の直接入力も可)", "所選連結會自動填入(也可直接輸入網址/ID)", "所选链接会自动填入(也可直接输入网址/ID)"],
  btn_dl_cursive: ["초서체 다운로드", "Download cursive", "草書をダウンロード", "下載草書", "下载草书"],
  ph_hf: ["Hugging Face 토큰 (hf_... — 제한 저장소용, 선택 입력)", "Hugging Face token (hf_... — for gated repos, optional)", "Hugging Face トークン(hf_... — 制限付きリポジトリ用、任意)", "Hugging Face 權杖(hf_... — 受限儲存庫用,選填)", "Hugging Face 令牌(hf_... — 受限仓库用,选填)"],
  log_ready: ["준비 완료. 원하는 링크를 선택한 뒤 다운로드 버튼을 클릭하세요.", "Ready. Pick a link, then click a download button.", "準備完了。リンクを選んでダウンロードボタンを押してください。", "準備完成。選擇連結後按下下載按鈕。", "准备完成。选择链接后点击下载按钮。"],
  stats_title: ["수집 데이터 현황", "Collected data", "収集データの状況", "已收集資料", "已收集数据"],
  stats_loading: ["집계 중...", "Counting...", "集計中...", "統計中...", "统计中..."],
  btn_reindex_stats: ["현황 새로고침 (폴더 스캔)", "Refresh (scan folders)", "更新(フォルダをスキャン)", "重新整理(掃描資料夾)", "刷新(扫描文件夹)"],
  th_dataset: ["데이터셋", "Dataset", "データセット", "資料集", "数据集"],
  th_link: ["원본 링크", "Source link", "元のリンク", "原始連結", "原始链接"],
  th_status: ["상태", "Status", "状態", "狀態", "状态"],
  th_size: ["용량", "Size", "容量", "容量", "容量"],
  th_note: ["비고", "Notes", "備考", "備註", "备注"],
  btn_search: ["자형 조회", "Look up forms", "字形を表示", "查詢字形", "查询字形"],
  invert: ["흑백 반전 (다크모드용)", "Invert black/white (for dark mode)", "白黒反転(ダークモード用)", "黑白反轉(深色模式用)", "黑白反转(深色模式用)"],
  btn_rescan: ["폴더 다시 스캔", "Rescan folders", "フォルダを再スキャン", "重新掃描資料夾", "重新扫描文件夹"],
  btn_draw: ["손글씨 · 사진으로 찾기", "Find by handwriting · photo", "手書き・写真で探す", "用手寫・照片查找", "用手写・照片查找"],
  btn_train: ["학습 과정 보기", "View training", "学習の過程を見る", "查看訓練過程", "查看训练过程"],
  index_badge: ["색인된 글자: {n}자", "Indexed characters: {n}", "索引済みの文字: {n}字", "已索引字數:{n} 字", "已索引字数:{n} 字"],
  draw_hint: ["마우스 · 터치모니터로 한자 쓰기", "Write a character with mouse · touchscreen", "マウス・タッチ画面で漢字を書く", "用滑鼠・觸控螢幕書寫漢字", "用鼠标・触摸屏书写汉字"],
  btn_recog: ["인식해서 조회", "Recognize & look up", "認識して表示", "辨識並查詢", "识别并查询"],
  btn_undo: ["되돌리기", "Undo", "元に戻す", "復原", "撤销"],
  btn_clear: ["지우기", "Clear", "消去", "清除", "清除"],
  file_choose: ["파일 선택", "Choose file", "ファイルを選択", "選擇檔案", "选择文件"],
  file_none: ["선택된 파일 없음", "No file chosen", "ファイルが選択されていません", "未選擇任何檔案", "未选择任何文件"],
  photo_hint: ["또는 한자/탁본 사진 업로드", "Or upload a photo of a character / rubbing", "または漢字・拓本の写真をアップロード", "或上傳漢字/拓本照片", "或上传汉字/拓本照片"],
  match_hint: ["글자를 쓰거나 사진을 올리면 학습한 모델이 후보를 고르고, 1순위 글자의 갑골문→초서 변천을 바로 보여줘요.", "Write a character or upload a photo: the trained model picks candidates and shows the top one's evolution from oracle-bone to cursive.", "文字を書くか写真を上げると、学習したモデルが候補を選び、第1候補の甲骨文→草書の変遷をすぐ表示します。", "書寫文字或上傳照片後,訓練好的模型會挑出候選字,並直接顯示第一名從甲骨文到草書的演變。", "书写文字或上传照片后,训练好的模型会挑出候选字,并直接显示第一名从甲骨文到草书的演变。"],
  links_loading: ["GitHub README에서 링크 탐색 중...", "Looking for links in the GitHub README...", "GitHub README からリンクを探しています...", "正在從 GitHub README 尋找連結...", "正在从 GitHub README 查找链接..."],
  links_none: ["자동 추출된 다운로드 링크가 없습니다. 직접 입력해 주세요.", "No download links were found. Please type one in.", "自動抽出されたリンクがありません。直接入力してください。", "沒有自動擷取到下載連結,請自行輸入。", "没有自动提取到下载链接,请自行输入。"],
  links_fail: ["링크 로드 실패", "Failed to load links", "リンクの読み込みに失敗", "連結載入失敗", "链接加载失败"],
  gdrive_link: ["GDrive 링크", "GDrive link", "GDrive リンク", "GDrive 連結", "GDrive 链接"],
  alert_target: ["다운로드할 링크 또는 Hugging Face ID를 선택/입력하세요.", "Choose or enter a link or Hugging Face ID to download.", "ダウンロードするリンクか Hugging Face ID を選択・入力してください。", "請選擇或輸入要下載的連結或 Hugging Face ID。", "请选择或输入要下载的链接或 Hugging Face ID。"],
  stats_summary: ["총 {c}자 · {i}장", "{c} characters · {i} images", "計 {c}字 · {i}枚", "共 {c} 字 · {i} 張", "共 {c} 字 · {i} 张"],
  n_chars: ["{n}자", "{n} chars", "{n}字", "{n} 字", "{n} 字"],
  n_imgs: ["{n}장", "{n} images", "{n}枚", "{n} 張", "{n} 张"],
  samples_label: ["조회 추천 한자:", "Suggested characters:", "おすすめの漢字:", "推薦查詢的字:", "推荐查询的字:"],
  timeline_of: ["의 변천", " — evolution", " の変遷", " 的演變", " 的演变"],
  stages_have: ["(8단계 중 {n}단계 자료 있음)", "({n} of 8 stages have images)", "(8段階中 {n}段階の資料あり)", "(8 個階段中有 {n} 個有資料)", "(8 个阶段中有 {n} 个有资料)"],
  indexing_wait: ["데이터 색인 중이에요. 끝나면 자동으로 다시 보여줘요 (처음 한 번은 몇 분 걸려요)", "Indexing data. This view refreshes automatically when it's done (the first run takes a few minutes)", "データを索引中です。終わると自動で再表示します(初回は数分かかります)", "正在建立資料索引,完成後會自動重新顯示(第一次需要幾分鐘)", "正在建立数据索引,完成后会自动重新显示(第一次需要几分钟)"],
  indexing_short: ["데이터 색인 중...", "Indexing data...", "データを索引中...", "正在建立索引...", "正在建立索引..."],
  no_data: ["자료 없음", "No images", "資料なし", "無資料", "无资料"],
  variant_badge: ["{c} 자형", "{c} form", "{c} の字形", "{c} 字形", "{c} 字形"],
  merged_with: ["간체·번체 함께 보기: {list}", "Simplified + traditional shown together: {list}", "簡体字・繁体字をまとめて表示: {list}", "簡體・繁體一起顯示：{list}", "简体・繁体一起显示：{list}"],
  thumb_page: ["{a} / {b} 묶음", "set {a} / {b}", "{a} / {b} 組", "第 {a} / {b} 組", "第 {a} / {b} 组"],
  no_data_sub: ["이 시대 자형은<br>아직 모으지 못했어요", "No form from this era<br>has been collected yet", "この時代の字形は<br>まだ集まっていません", "這個時代的字形<br>還沒有收集到", "这个时代的字形<br>还没有收集到"],
  no_match: ["인식된 글자가 없습니다.", "No character recognized.", "認識された文字がありません。", "沒有辨識出文字。", "没有识别出文字。"],
  cand_click: ["후보 클릭:", "Click a candidate:", "候補をクリック:", "點選候選字:", "点击候选字:"],
  script_est: ["서체 추정: {name} ({s}%)", "Estimated script: {name} ({s}%)", "推定書体: {name} ({s}%)", "推測書體:{name}({s}%)", "推测书体:{name}({s}%)"],
  recog_hand: ["손글씨 인식 중...", "Recognizing handwriting...", "手書きを認識中...", "正在辨識手寫...", "正在识别手写..."],
  recog_photo: ["사진 인식 중...", "Recognizing photo...", "写真を認識中...", "正在辨識照片...", "正在识别照片..."],

  // 학습 과정 페이지
  tr_title: ["학습 과정", "Training", "学習の過程", "訓練過程", "训练过程"],
  tr_h1: ["한자 인식 모델 학습 과정", "How the character recognition model was trained", "漢字認識モデルの学習過程", "漢字辨識模型的訓練過程", "汉字识别模型的训练过程"],
  tr_back: ["← 뷰어로 돌아가기", "← Back to viewer", "← ビューアに戻る", "← 回到檢視器", "← 返回查看器"],
  tr_poll: ["이 페이지는 45초마다 Kaggle 상태를 다시 받아와요.", "This page re-checks the Kaggle status every 45 seconds.", "このページは45秒ごとに Kaggle の状態を取得し直します。", "本頁每 45 秒重新取得一次 Kaggle 狀態。", "本页每 45 秒重新获取一次 Kaggle 状态。"],
  tr_s1: ["1. 지금 상태", "1. Current status", "1. 現在の状態", "1. 目前狀態", "1. 当前状态"],
  tr_kaggle: ["Kaggle에서 직접 보기:", "View on Kaggle:", "Kaggle で直接見る:", "在 Kaggle 上查看:", "在 Kaggle 上查看:"],
  tr_checked: ["확인: {t}", "Checked: {t}", "確認: {t}", "檢查時間:{t}", "检查时间:{t}"],
  tr_none: ["(아직 없음)", "(none yet)", "(まだありません)", "(尚無)", "(暂无)"],
  tr_s2: ["2. 학습 데이터", "2. Training data", "2. 学習データ", "2. 訓練資料", "2. 训练数据"],
  tr_s2_desc: ["모은 이미지를 64x64 흑백으로 맞추고(글자=흰색), 글자당·시대당 최대 25장까지 썼어요. 10%는 시험용(검증)으로 따로 떼어 두고 학습엔 안 써요.", "Collected images were converted to 64x64 grayscale (character = white), using at most 25 per character per era. 10% are held out for validation and never used for training.", "集めた画像を64x64の白黒(文字=白)にそろえ、文字・時代ごとに最大25枚使いました。10%は検証用に取り分け、学習には使いません。", "收集的圖片統一為 64x64 灰階(字=白色),每個字每個時代最多用 25 張。10% 另外留作驗證,不用於訓練。", "收集的图片统一为 64x64 灰度(字=白色),每个字每个时代最多用 25 张。10% 另外留作验证,不用于训练。"],
  tr_ds_line: ["글자 종류 <b>{c}</b>개 · 전체 <b>{t}</b>장", "<b>{c}</b> character classes · <b>{t}</b> images in total", "文字の種類 <b>{c}</b> · 全 <b>{t}</b> 枚", "字種 <b>{c}</b> 個 · 共 <b>{t}</b> 張", "字种 <b>{c}</b> 个 · 共 <b>{t}</b> 张"],
  tr_era: ["시대", "Era", "時代", "時代", "时代"],
  tr_train: ["학습", "Train", "学習", "訓練", "训练"],
  tr_val: ["검증", "Validation", "検証", "驗證", "验证"],
  tr_count: ["개수", "Count", "件数", "數量", "数量"],
  tr_stage_samples: ["시대별 예시 (위에서부터 갑골문 · 금문 · 춘추 · 전국 · 소전 · 예서 · 행서 · 초서)", "Examples by era (top to bottom: oracle-bone · bronze · spring and autumn · warring states · small seal · clerical · running · cursive)", "時代別の例(上から 甲骨文・金文・春秋・戦国・小篆・隷書・行書・草書)", "各時代範例(由上而下:甲骨文・金文・春秋・戰國・小篆・隸書・行書・草書)", "各时代示例(从上到下:甲骨文・金文・春秋・战国・小篆・隶书・行书・草书)"],
  tr_s3: ["3. 데이터 늘리기(증강)", "3. Data augmentation", "3. データ拡張", "3. 資料擴增", "3. 数据增强"],
  tr_s3_desc: ["같은 이미지를 매번 조금씩 돌리고, 키우고, 굵게/가늘게, 번지게, 손글씨처럼 얇은 선으로 바꿔서 보여줘요. 모델이 사진 한 장을 외우지 않고 \"모양의 핵심\"을 배우게 하는 장치예요. 맨 왼쪽이 원본이에요.", "Each time, the same image is slightly rotated, scaled, thickened/thinned, blurred, or turned into thin handwriting-like lines. This makes the model learn the essence of the shape instead of memorizing one picture. The leftmost image is the original.", "同じ画像を毎回少しずつ回転・拡大・太く/細く・ぼかし・手書き風の細線に変えて見せます。モデルが1枚の画像を暗記せず「形の本質」を学ぶための工夫です。いちばん左が元画像です。", "同一張圖每次都稍微旋轉、縮放、變粗/變細、模糊,或變成像手寫的細線。這樣模型就不會死背一張圖,而是學到「形狀的核心」。最左邊是原圖。", "同一张图每次都稍微旋转、缩放、变粗/变细、模糊,或变成像手写的细线。这样模型就不会死记一张图,而是学到“形状的核心”。最左边是原图。"],
  tr_s4: ["4. 학습 곡선", "4. Learning curves", "4. 学習曲線", "4. 學習曲線", "4. 学习曲线"],
  tr_s4_desc: ["손실(빨강, 오른쪽 축)은 \"얼마나 틀렸나\"라서 내려가야 좋고, 정확도(왼쪽 축)는 올라가야 좋아요. 학습정확도보다 검증정확도가 많이 낮으면 외우기만 한 것(과적합)이에요.", "Loss (red, right axis) measures how wrong the model is, so lower is better; accuracy (left axis) should go up. If validation accuracy is far below training accuracy, the model is only memorizing (overfitting).", "損失(赤、右軸)は「どれだけ間違えたか」なので下がるほど良く、正解率(左軸)は上がるほど良いです。検証正解率が学習正解率よりずっと低ければ、暗記しただけ(過学習)です。", "損失(紅色,右軸)代表「錯多少」,越低越好;準確率(左軸)越高越好。若驗證準確率遠低於訓練準確率,表示模型只是死背(過擬合)。", "损失(红色,右轴)代表“错多少”,越低越好;准确率(左轴)越高越好。若验证准确率远低于训练准确率,表示模型只是死记(过拟合)。"],
  tr_lg_top1: ["검증 top-1", "Validation top-1", "検証 top-1", "驗證 top-1", "验证 top-1"],
  tr_lg_top5: ["검증 top-5", "Validation top-5", "検証 top-5", "驗證 top-5", "验证 top-5"],
  tr_lg_train: ["학습 정확도", "Training accuracy", "学習正解率", "訓練準確率", "训练准确率"],
  tr_lg_loss: ["손실", "Loss", "損失", "損失", "损失"],
  tr_chart_wait: ["첫 바퀴(epoch)가 끝나면 그래프가 그려져요.", "The chart appears after the first epoch.", "最初のエポックが終わるとグラフが描かれます。", "第一輪(epoch)結束後會畫出圖表。", "第一轮(epoch)结束后会画出图表。"],
  tr_epoch_line: ["바퀴 {e}/{n} · 검증 top-1 {a}% · top-5 {b}% · 학습률 {lr}", "Epoch {e}/{n} · val top-1 {a}% · top-5 {b}% · learning rate {lr}", "エポック {e}/{n} · 検証 top-1 {a}% · top-5 {b}% · 学習率 {lr}", "第 {e}/{n} 輪 · 驗證 top-1 {a}% · top-5 {b}% · 學習率 {lr}", "第 {e}/{n} 轮 · 验证 top-1 {a}% · top-5 {b}% · 学习率 {lr}"],
  tr_s5: ["5. 실시간 로그 (Kaggle 콘솔)", "5. Live log (Kaggle console)", "5. リアルタイムログ(Kaggle コンソール)", "5. 即時記錄(Kaggle 主控台)", "5. 实时日志(Kaggle 控制台)"],
  tr_loading: ["불러오는 중...", "Loading...", "読み込み中...", "載入中...", "加载中..."],
  tr_nolog: ["(아직 로그 없음)", "(no log yet)", "(まだログはありません)", "(尚無記錄)", "(暂无日志)"],
  tr_s6: ["6. 결과: 시험 이미지 예측", "6. Results: predictions on test images", "6. 結果: テスト画像の予測", "6. 結果:測試圖片的預測", "6. 结果:测试图片的预测"],
  tr_s6_wait: ["학습이 끝나면 여기에 나와요.", "Results appear here when training finishes.", "学習が終わるとここに表示されます。", "訓練結束後會顯示在這裡。", "训练结束后会显示在这里。"],
  tr_final: ["최종 검증 top-1 <b>{a}%</b>, top-5 <b>{b}%</b>", "Final validation top-1 <b>{a}%</b>, top-5 <b>{b}%</b>", "最終検証 top-1 <b>{a}%</b>、top-5 <b>{b}%</b>", "最終驗證 top-1 <b>{a}%</b>,top-5 <b>{b}%</b>", "最终验证 top-1 <b>{a}%</b>,top-5 <b>{b}%</b>"],
  tr_samples: ["시험 이미지 48장 (8x6 그리드)과 예측 결과", "48 test images (8x6 grid) and predictions", "テスト画像48枚(8x6)と予測結果", "48 張測試圖片(8x6 格)與預測結果", "48 张测试图片(8x6 网格)与预测结果"],
  // Kaggle 상태
  ks_none: ["아직 시작 안 함", "Not started yet", "まだ開始していません", "尚未開始", "尚未开始"],
  ks_queued: ["대기열에서 GPU 기다리는 중", "Waiting in queue for a GPU", "キューで GPU を待っています", "排隊等待 GPU 中", "排队等待 GPU 中"],
  ks_running: ["GPU로 학습 중", "Training on GPU", "GPU で学習中", "正在用 GPU 訓練", "正在用 GPU 训练"],
  ks_done: ["학습 완료", "Training complete", "学習完了", "訓練完成", "训练完成"],
  ks_error: ["오류로 멈춤", "Stopped with an error", "エラーで停止", "因錯誤停止", "因错误停止"],
  ks_cancel: ["취소됨", "Cancelled", "キャンセル済み", "已取消", "已取消"],
  ks_checkerr: ["상태 확인 오류: ", "Status check error: ", "状態確認エラー: ", "狀態檢查錯誤:", "状态检查错误:"],
};

const STAGE_CODES = ["OBC", "BI", "SAC", "WSC", "SS", "CS", "RUNNING", "CURSIVE", "FONT"];
const KO_STAGE = { "갑골문": "OBC", "금문": "BI", "춘추": "SAC", "전국": "WSC", "소전": "SS", "예서": "CS", "행서": "RUNNING", "초서": "CURSIVE", "현대폰트": "FONT", "현대 해서": "FONT" };

function getLang() {
  const l = localStorage.getItem("uiLang");
  return l in LI ? l : "ko";
}
function t(key, vars) {
  const row = T[key];
  let s = row ? (row[LI[getLang()]] ?? row[0]) : key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split("{" + k + "}").join(v);
  return s;
}
function stageName(code) { return T["st_" + code] ? t("st_" + code) : code; }
function stageChain() { return STAGE_CODES.slice(0, 8).map(stageName).join(" → "); }
function fmtNum(n) {
  const loc = { "ko": "ko-KR", "en": "en-US", "ja": "ja-JP", "zh-Hant": "zh-TW", "zh-Hans": "zh-CN" }[getLang()];
  return Number(n).toLocaleString(loc);
}

// 서버가 한국어로 만든 문구(상태, 로그, 데이터셋 표)를 고른 언어로 바꿈
// P[i] = [한국어(문자열 또는 정규식), en, ja, zh-Hant, zh-Hans]  (정규식이면 $1.. 사용 가능)
const P = [
  ["일부 확보 (압축 해제)", "Partly obtained (extracted)", "一部取得(展開済み)", "部分取得(已解壓)", "部分获取(已解压)"],
  ["압축파일만 확보", "Archives only", "圧縮ファイルのみ取得", "僅取得壓縮檔", "仅获取压缩包"],
  ["압축파일 확보", "Archives obtained", "圧縮ファイル取得済み", "已取得壓縮檔", "已获取压缩包"],
  ["확보 완료", "Obtained", "取得完了", "已取得", "已获取"],
  ["미확보", "Not obtained", "未取得", "未取得", "未获取"],
  ["다운로드 전 (로그인 불필요)", "Not downloaded (no login needed)", "未ダウンロード(ログイン不要)", "尚未下載(無須登入)", "尚未下载(无需登录)"],
  ["다운로드 전", "Not downloaded", "未ダウンロード", "尚未下載", "尚未下载"],
  ["다운로드 완료", "Downloaded", "ダウンロード完了", "下載完成", "下载完成"],
  ["bei.zip / tie.zip 압축 해제됨 (wild.zip은 별도 암호 필요)", "bei.zip / tie.zip extracted (wild.zip needs a separate password)", "bei.zip / tie.zip 展開済み(wild.zip は別途パスワードが必要)", "bei.zip / tie.zip 已解壓(wild.zip 需另外的密碼)", "bei.zip / tie.zip 已解压(wild.zip 需另外的密码)"],
  ["압축 해제 대기 중", "Waiting to extract", "展開待ち", "等待解壓", "等待解压"],
  ["제한 저장소 (접근 승인 및 HF 토큰 필요)", "Gated repo (needs access approval and an HF token)", "制限付きリポジトリ(アクセス承認と HF トークンが必要)", "受限儲存庫(需存取核准與 HF 權杖)", "受限仓库(需访问批准与 HF 令牌)"],
  ["압축파일: ", "Archives: ", "圧縮ファイル: ", "壓縮檔:", "压缩包:"],
  ["폴더: ", "Folders: ", "フォルダ: ", "資料夾:", "文件夹:"],
  ["EVOBC (갑골문~예서)", "EVOBC (oracle-bone to clerical)", "EVOBC(甲骨文〜隷書)", "EVOBC(甲骨文~隸書)", "EVOBC(甲骨文~隶书)"],
  ["HCSU (초서 포함 5대 서체)", "HCSU (5 major scripts incl. cursive)", "HCSU(草書を含む5大書体)", "HCSU(含草書的五大書體)", "HCSU(含草书的五大书体)"],
  ["UniCalli (초서 포함)", "UniCalli (incl. cursive)", "UniCalli(草書を含む)", "UniCalli(含草書)", "UniCalli(含草书)"],
  ["5대 서체·초서 대규모 데이터셋", "large dataset of 5 scripts incl. cursive", "5大書体・草書の大規模データセット", "五大書體・草書大型資料集", "五大书体・草书大型数据集"],
  ["글자별 라벨·초서 포함", "per-character labels, incl. cursive", "文字ごとのラベル・草書を含む", "逐字標註・含草書", "逐字标注・含草书"],
  ["초서 특화 GitHub", "cursive-focused GitHub", "草書特化 GitHub", "草書專門 GitHub", "草书专门 GitHub"],
  ["초기 데이터 색인 및 손글씨 템플릿 생성 중...", "Indexing data and building handwriting templates...", "データの索引と手書きテンプレートを作成中...", "正在建立資料索引與手寫範本...", "正在建立数据索引与手写模板..."],
  [/준비 완료! 색인된 한자: ([\d,]+)자/g, "Ready! Indexed characters: $1", "準備完了!索引済みの漢字: $1字", "準備完成!已索引漢字:$1 字", "准备完成!已索引汉字:$1 字"],
  [/폴더 재스캔 완료: ([\d,]+)자/g, "Folder rescan done: $1 characters", "フォルダ再スキャン完了: $1字", "資料夾重新掃描完成:$1 字", "文件夹重新扫描完成:$1 字"],
  [/완료! 전체 색인된 한자 수: ([\d,]+)자/g, "Done! Total indexed characters: $1", "完了!索引済み漢字の総数: $1字", "完成!已索引漢字總數:$1 字", "完成!已索引汉字总数:$1 字"],
  ["다운로드 준비 중", "Preparing download", "ダウンロード準備中", "準備下載中", "准备下载中"],
  ["Hugging Face 다운로드 시작", "Starting Hugging Face download", "Hugging Face ダウンロード開始", "開始 Hugging Face 下載", "开始 Hugging Face 下载"],
  ["URL 직접 다운로드 시작", "Starting direct URL download", "URL 直接ダウンロード開始", "開始直接下載網址", "开始直接下载网址"],
  ["오류 발생", "Error", "エラー発生", "發生錯誤", "发生错误"],
  [/진행 중\.\.\. 경과 (\d+)초 \| 폴더 크기: ([\d.]+) GB \| 파일: ([\d,]+)개/g, "in progress... $1s elapsed | folder size: $2 GB | files: $3", "進行中... 経過 $1秒 | フォルダ容量: $2 GB | ファイル: $3個", "進行中... 已過 $1 秒 | 資料夾大小:$2 GB | 檔案:$3 個", "进行中... 已过 $1 秒 | 文件夹大小:$2 GB | 文件:$3 个"],
  ["[초서체]", "[Cursive]", "[草書]", "[草書]", "[草书]"],
];

// Kaggle 학습 로그(한국어 설명)를 고른 언어로
const LP = [
  [/\[1단계\] 데이터 불러오기/g, "[Step 1] Loading data", "[ステップ1] データ読み込み", "[步驟 1] 載入資料", "[步骤 1] 加载数据"],
  [/글자 종류\(클래스\) (\d+)개, 학습용 ([\d,]+)장, 검증용 ([\d,]+)장 \(검증용은 학습에 안 쓰고 실력 확인에만 씀\)/g,
    "$1 character classes, $2 training images, $3 validation images (validation images are never trained on, only used to check skill)",
    "文字の種類(クラス) $1、学習用 $2枚、検証用 $3枚(検証用は学習に使わず実力確認だけに使う)",
    "字種(類別)$1 個,訓練用 $2 張,驗證用 $3 張(驗證用的不拿來訓練,只用來檢查實力)",
    "字种(类别)$1 个,训练用 $2 张,验证用 $3 张(验证用的不拿来训练,只用来检查实力)"],
  [/학습\s+([\d,]+)장 \/ 검증\s+([\d,]+)장/g, "train $1 / val $2", "学習 $1枚 / 検証 $2枚", "訓練 $1 張 / 驗證 $2 張", "训练 $1 张 / 验证 $2 张"],
  [/이미지는 64x64 흑백, 글자=흰색 배경=검정으로 맞춰 둠/g, "Images are 64x64 grayscale, character = white, background = black", "画像は64x64の白黒、文字=白・背景=黒にそろえてある", "圖片統一為 64x64 灰階,字=白色、背景=黑色", "图片统一为 64x64 灰度,字=白色、背景=黑色"],
  [/\[2단계\] 모델 구조 \(작은 ResNet\)/g, "[Step 2] Model architecture (small ResNet)", "[ステップ2] モデル構造(小さな ResNet)", "[步驟 2] 模型結構(小型 ResNet)", "[步骤 2] 模型结构(小型 ResNet)"],
  [/입력 64x64 -> 합성곱 층 17개\(잔차 블록 8개\)가 획·모양 특징을 뽑음 -> 64x64가 4x4로 줄면서 채널 48->512/g,
    "Input 64x64 -> 17 convolution layers (8 residual blocks) extract stroke/shape features -> 64x64 shrinks to 4x4 while channels grow 48->512",
    "入力 64x64 -> 畳み込み層17個(残差ブロック8個)が画・形の特徴を抽出 -> 64x64が4x4に縮みチャンネルは48->512",
    "輸入 64x64 -> 17 個卷積層(8 個殘差區塊)擷取筆畫・形狀特徵 -> 64x64 縮成 4x4,通道 48->512",
    "输入 64x64 -> 17 个卷积层(8 个残差块)提取笔画・形状特征 -> 64x64 缩成 4x4,通道 48->512"],
  [/-> 글자 (\d+)개 중 하나를 맞히는 출력 \+ 보조로 시대\(서체\) 맞히기 출력/g,
    "-> an output that picks one of $1 characters + an auxiliary output that guesses the era (script)",
    "-> $1字の中から1つを当てる出力 + 補助として時代(書体)を当てる出力",
    "-> 從 $1 個字中選出一個的輸出 + 輔助的時代(書體)判斷輸出",
    "-> 从 $1 个字中选出一个的输出 + 辅助的时代(书体)判断输出"],
  [/학습할 숫자\(파라미터\) 수: ([\d,]+)개/g, "Number of learnable values (parameters): $1", "学習する数(パラメータ)の数: $1個", "要學習的數值(參數)數量:$1 個", "要学习的数值(参数)数量:$1 个"],
  [/\[3단계\] 학습 설정: 매 단계마다 이미지를 무작위로 돌리고·키우고·번지게·얇게\(손글씨 흉내\) 바꿔서 외우기 대신 일반화하게 함/g,
    "[Step 3] Training setup: every step randomly rotates, scales, blurs and thins (handwriting-like) the images so the model generalizes instead of memorizing",
    "[ステップ3] 学習設定: 毎回画像をランダムに回転・拡大・ぼかし・細線化(手書き風)して、暗記ではなく汎化させる",
    "[步驟 3] 訓練設定:每一步隨機旋轉・縮放・模糊・變細(模仿手寫)圖片,讓模型學會概括而非死背",
    "[步骤 3] 训练设置:每一步随机旋转・缩放・模糊・变细(模仿手写)图片,让模型学会泛化而非死记"],
  [/손실\(loss\)=틀린 정도\(낮을수록 좋음\), top-1=1순위로 맞힌 비율, top-5=5순위 안에 정답이 있는 비율/g,
    "loss = how wrong (lower is better), top-1 = share right on the first guess, top-5 = share with the answer in the top 5",
    "損失(loss)=間違いの度合い(低いほど良い)、top-1=第1候補で当たった割合、top-5=上位5つに正解がある割合",
    "損失(loss)=錯誤程度(越低越好),top-1=第一名就猜對的比例,top-5=正解在前五名內的比例",
    "损失(loss)=错误程度(越低越好),top-1=第一名就猜对的比例,top-5=正解在前五名内的比例"],
  [/\[4단계\] 학습 시작: (\d+)바퀴\(epoch\), 한 번에 (\d+)장씩/g, "[Step 4] Training starts: $1 epochs, $2 images per batch", "[ステップ4] 学習開始: $1エポック、1回に$2枚ずつ", "[步驟 4] 開始訓練:$1 輪(epoch),每批 $2 張", "[步骤 4] 开始训练:$1 轮(epoch),每批 $2 张"],
  [/바퀴\s+(\d+)\/(\d+) \| 손실 ([\d.]+) \| 학습정확도\s+([\d.]+)% \| 검증 top-1\s+([\d.]+)% top-5\s+([\d.]+)% \| 학습률 ([\d.]+) \| (\d+)초/g,
    "Epoch $1/$2 | loss $3 | train acc $4% | val top-1 $5% top-5 $6% | lr $7 | $8s",
    "エポック $1/$2 | 損失 $3 | 学習正解率 $4% | 検証 top-1 $5% top-5 $6% | 学習率 $7 | $8秒",
    "第 $1/$2 輪 | 損失 $3 | 訓練準確率 $4% | 驗證 top-1 $5% top-5 $6% | 學習率 $7 | $8 秒",
    "第 $1/$2 轮 | 损失 $3 | 训练准确率 $4% | 验证 top-1 $5% top-5 $6% | 学习率 $7 | $8 秒"],
  [/(갑골문|금문|춘추|전국|소전|예서|행서|초서)([\d.]+)/g, "$1 $2", "$1 $2", "$1 $2", "$1 $2"],
  [/시대별 top-1:/g, "top-1 by era:", "時代別 top-1:", "各時代 top-1:", "各时代 top-1:"],
  [/\[5단계\] 최종 결과/g, "[Step 5] Final results", "[ステップ5] 最終結果", "[步驟 5] 最終結果", "[步骤 5] 最终结果"],
  [/정답 (\S+) -> 예측/g, "answer $1 -> predicted", "正解 $1 -> 予測", "正解 $1 -> 預測", "正解 $1 -> 预测"],
];

function applyRules(text, rules) {
  const i = LI[getLang()];
  if (!text || i === 0) return text;
  let s = String(text);
  for (const r of rules) {
    const rep = r[i];
    if (r[0] instanceof RegExp) s = s.replace(r[0], rep);
    else s = s.split(r[0]).join(rep);
  }
  return s;
}
function replaceStageWords(s) {
  if (getLang() === "ko") return s;
  // 긴 이름부터 (현대 해서 > 현대폰트 …)
  const keys = Object.keys(KO_STAGE).sort((a, b) => b.length - a.length);
  for (const k of keys) s = s.split(k).join(stageName(KO_STAGE[k]));
  return s;
}
function trServer(text) { return replaceStageWords(applyRules(text, P)); }
function trLog(text) { return replaceStageWords(applyRules(applyRules(text, LP), P)); }
function trKaggleStatus(s) {
  const m = { "아직 시작 안 함": "ks_none", "대기열에서 GPU 기다리는 중": "ks_queued", "GPU로 학습 중": "ks_running", "학습 완료": "ks_done", "오류로 멈춤": "ks_error", "취소됨": "ks_cancel" };
  if (m[s]) return t(m[s]);
  if (s && s.startsWith("상태 확인 오류: ")) return t("ks_checkerr") + s.slice("상태 확인 오류: ".length);
  return s;
}

// data-i18n="key" -> textContent, data-i18n-html -> innerHTML, data-i18n-ph -> placeholder
function applyI18n() {
  const lang = getLang();
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-html]").forEach(el => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll("[data-i18n-ph]").forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
  document.querySelectorAll("[data-stage-chain]").forEach(el => { el.textContent = stageChain(); });
  const sel = document.getElementById("langSelect");
  if (sel) sel.value = lang;
}
function buildLangSelect(onChange) {
  const sel = document.getElementById("langSelect");
  if (!sel) return;
  sel.innerHTML = LANGS.map(([c, n]) => `<option value="${c}">${n}</option>`).join("");
  sel.value = getLang();
  sel.onchange = () => { localStorage.setItem("uiLang", sel.value); applyI18n(); if (onChange) onChange(); };
}

// 세 페이지 공통 상단 메뉴 (뷰어 / 다운로드 / 학습 과정 + 언어 선택)
function buildNav(current, onLangChange) {
  const nav = document.getElementById("navbar");
  if (!nav) return;
  const items = [["viewer", "/", "nav_viewer"], ["download", "/download", "nav_download"], ["train", "/train", "nav_train"]];
  nav.innerHTML = `<div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap; padding:10px 0 14px; margin-bottom:14px; border-bottom:1px solid #2a2f3a;">
    <span data-i18n="app_name" style="font-weight:700; color:#e8e8e8; margin-right:12px;"></span>
    ${items.map(([k, href, key]) => `<a href="${href}" data-i18n="${key}" style="text-decoration:none; padding:7px 14px; border-radius:8px; font-size:13px; font-weight:600; ${k === current ? "background:#4fc3f7; color:#0f1115;" : "background:#252a34; color:#e8e8e8;"}"></a>`).join("")}
    <label style="margin-left:auto; font-size:13px; color:#a0a0a0;"><span data-i18n="lang_label"></span> <select id="langSelect"></select></label>
  </div>`;
  const titleKey = { viewer: "app_name", download: "nav_download", train: "nav_train" }[current];
  const setTitle = () => { document.title = current === "viewer" ? t("app_name") : t(titleKey) + " · " + t("app_name"); };
  buildLangSelect(() => { setTitle(); if (onLangChange) onLangChange(); });
  setTitle();
}
