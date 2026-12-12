# Voice Agent Architecture Record — Trợ lý Nha khoa An Tâm

Tài liệu kiến trúc cho Voice Agent hỏi đáp tiếng Việt domain **Phòng khám Nha khoa An Tâm**.
Mọi số liệu latency và kết quả thử nghiệm đều đo trực tiếp trên máy thật từ `logs/transcript-*.jsonl`
và lệnh `voice-agent latency`.

## 1. System overview

**Domain:** Hỏi đáp dịch vụ và quy trình khám chữa răng tại **Phòng khám Nha khoa An Tâm**.
**Người dùng mục tiêu:** Khách hàng tìm hiểu nhanh qua giọng nói trước khi đến khám (giờ mở cửa,
địa chỉ/gửi xe, đặt/đổi lịch, bảng giá dịch vụ, trả góp niềng răng, chăm sóc sau nhổ răng khôn,
trẻ em, phụ nữ mang thai, bảo hiểm, thanh toán, khám cấp cứu).
**Ngoài phạm vi:** Chẩn đoán bệnh lý, kê đơn thuốc kháng sinh/thuốc uống, các chuyên khoa khác
(mắt, tim mạch…) và câu hỏi đời sống không liên quan → từ chối lịch sự và khuyên liên hệ trực tiếp
bác sĩ.

```mermaid
flowchart LR
    U(["🧑 Khách hàng"]) -->|giọng nói| T1["SmallWebRTC<br/>localhost:7860/client"]
    T1 --> VAD["Silero VAD<br/>stop 0.6s · conf 0.7"]
    VAD --> STT["Gemini STT<br/>gemini-3.5-flash-lite · vi"]
    STT --> LLM["Google LLM<br/>gemini-3.1-flash-lite · temp 0.2"]
    LLM <-->|search_knowledge| KB[("📚 knowledge/faq.md<br/>18 mục")]
    LLM --> TTS["Cartesia TTS<br/>sonic-3.6 · vi"]
    TTS --> T2["SmallWebRTC"] -->|giọng nói| U
    LLM -.-> LOG[("📝 logs/transcript-*.jsonl")]
    OBS["⏱️ LatencyObserver"] -.->|"user_stopped → bot_started"| LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS,OBS ai
    class KB,LOG data
```

**Mở rộng kiến trúc so với starter kit:**
- Thêm provider `google` chính chủ cho LLM (`GoogleLLMService` trong `src/voice_agent/services.py`)
  nhằm xử lý đầy đủ `thought_signature` khi gọi tool `search_knowledge` (tránh lỗi HTTP 400 gặp
  phải khi dùng endpoint tương thích OpenAI của Gemini 3+).
- Thêm `GeminiSTTService` (`src/voice_agent/gemini_stt.py`, kế thừa `SegmentedSTTService`) dùng
  trực tiếp `GEMINI_API_KEY` (và hỗ trợ thêm `GroqSTTService` khi cần STT siêu nhanh) để cải thiện
  nhận dạng tiếng Việt chuyên ngành nha khoa.
- **Bài nâng cao C (Đo latency tự động):** Thêm `LatencyObserver` (`src/voice_agent/observers.py`,
  gắn vào `PipelineWorker` trong `src/voice_agent/bot.py`) ghi chính xác thời điểm
  `UserStoppedSpeakingFrame` và `BotStartedSpeakingFrame` vào `logs/transcript-*.jsonl`, kèm module
  thống kê `src/voice_agent/latency.py` và lệnh CLI `voice-agent latency logs/transcript-*.jsonl`
  tính Mean, p50, p90, Min, Max.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Google `GeminiSTTService` (`gemini-3.5-flash-lite`) | `AGENT_LANGUAGE=vi`, `trailing_silence_secs=0.2`, `ttfs_p99_latency=3.0` | Nhận dạng tiếng Việt chuyên ngành nha khoa đạt 100% trong thử nghiệm #3 (khắc phục hoàn toàn lỗi nghe nhầm *"đau răng"* → *"rau răm"*, *"niềng răng"* → *"điểm răng"* của Deepgram) |
| LLM | Google `GoogleLLMService` (`gemini-3.1-flash-lite`) | `temperature=0.2`, `max_tokens=150` | Hỗ trợ native function calling & `thought_signature`; tách model riêng khỏi STT để tránh chạm hạn mức RPM; `temperature=0.2` bám tài liệu, `max_tokens=150` giúp câu ngắn dễ nghe |
| TTS | Cartesia `CartesiaTTSService` (`sonic-3.6` mặc định) | `voice=f786b574-daa5-4673-aa0c-cbe3e8534c02`, `language=vi` | Streaming độ trễ thấp, phát âm tiếng Việt tự nhiên, không bị ngắt nhịp câu |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | `0.2s` hay cắt đôi câu; `0.4s` vẫn cắt khi ngập ngừng lâu; `0.6s` giữ 0 lần cắt lời mà vẫn nhanh hơn `0.7s` |
| Knowledge base | 18 mục trong `knowledge/faq.md` (Nha khoa An Tâm) | `KB_TOP_K=2`, `KB_MIN_SCORE=0.2` | Top 2 đủ ngữ cảnh cho mỗi câu hỏi, prompt gọn hơn; đạt 100% (22/22) retrieval offline |
| Latency observer | `LatencyObserver` (`pipecat.observers.BaseObserver`) | `observe_every_push=False` | Tự động ghi `latency_secs` từng lượt vào JSONL, tổng hợp bằng `voice-agent latency` |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi sau STT"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|không| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu ngắn<br/>chỉ từ results, không markdown"]
    F -->|false| R3["Từ chối lịch sự + khuyên<br/>liên hệ trực tiếp bác sĩ"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **Bắt buộc grounding (`src/voice_agent/prompts.py`):** System prompt yêu cầu mọi câu hỏi kiến
  thức đều phải gọi `search_knowledge`, chỉ dùng thông tin tool trả về, tối đa 3 câu ngắn, cấm
  markdown, emoji, bảng và gạch đầu dòng để TTS đọc tự nhiên.
- **Xử lý `found=false` và an toàn y tế:** Khi `search_knowledge` trả về `found=false` (điểm nhỏ hơn
  `KB_MIN_SCORE=0.2`), bot phải nói *"Xin lỗi, mình chưa có thông tin này trong tài liệu."* Đồng thời
  `AGENT_PERSONA` bổ sung ràng buộc tuyệt đối không chẩn đoán bệnh hay kê đơn thuốc (như thuốc kháng
  sinh, thực phẩm chức năng) và luôn khuyên khách hàng liên hệ trực tiếp bác sĩ.
- **Bảo vệ dữ liệu nhạy cảm:** `TranscriptLogger` chỉ lưu văn bản hội thoại và bản ghi latency trong
  `logs/transcript-*.jsonl` (được ignore trong `.gitignore`). Không lưu file ghi âm, không lưu API
  key vào log hay mã nguồn; `config.summary()` luôn che key bằng `mask_secret`.

## 4. Thí nghiệm tuning

Đo latency tự động bằng `LatencyObserver` (từ `UserStoppedSpeakingFrame` đến
`BotStartedSpeakingFrame`) và tổng hợp bằng lệnh `voice-agent latency <file>`. Mỗi cấu hình thử trên
cùng bộ 6 câu hỏi đại diện của domain Nha khoa An Tâm (gồm 1 câu cố tình ngập ngừng *"cho em hỏi…
ờ…"* và 1 câu ngoài phạm vi hỏi kê đơn thuốc kháng sinh).

| # | Thay đổi so với baseline | Latency TB / p90 (s) | Số lần bị cắt lời / tách câu | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`STT=deepgram:nova-3`, `LLM=google:gemini-3.1-flash-lite`, `VAD=0.2`, `max_tokens=300`, `temp=0.3`, `KB_TOP_K=3`) · session `5c2e3ef0` | 3.25 / 5.06 | 5 tách câu, 3 `interrupted` | 6/6 | `VAD=0.2` cắt đôi câu liên tục làm LLM gọi lại nhiều lượt; Deepgram nghe nhầm nhiều từ (*"đau răng"* → *"rau răm"*) |
| 1 | `VAD_STOP_SECS=0.7` · session `42882608` | 5.72 / 8.66 | 1 tách phụ, 0 `interrupted` | 5/6 | Hết cắt lời nhưng `VAD=0.7` lớn hơn `ttfs_p99` của Deepgram (0.35s) làm tăng độ trễ; câu 4 bị Deepgram nghe nhầm *"niềng răng"* → *"điểm răng"* |
| 2 | `STT=google:gemini-3.1-flash-lite`, `VAD=0.6`, `max_tokens=150`, `temp=0.2`, `KB_TOP_K=2` · session `a5f3e483` | 1.88 / 3.31 | 0 tách câu, 0 `interrupted` | 6/6 | Latency thấp nhất (Mean 1.88s), không cắt lời; nhưng chung model STT+LLM dễ đụng RPM và prompt STT cũ đôi lúc nhận nhầm tiếng Anh (`"Fine."`) hoặc *"cao dăm"* |
| 3 | `STT=google:gemini-3.5-flash-lite` + prompt STT khóa dấu tiếng Việt + `trailing_silence=0.2` + `VAD=0.4` · session `bde6f7e2` | 4.71 / 8.95 | 1 tách câu khi ngập ngừng, 0 `interrupted` | 6/6 | **STT tiếng Việt đạt 100%** ở cả 6/6 lượt (hết hẳn lỗi nghe nhầm), 3 lượt đầu nhanh 1.13–2.84s; `VAD=0.4` vẫn tách câu khi ngập ngừng lâu |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#5e35b1"}}}}%%
xychart-beta
    title "Latency trung bình đo tự động theo cấu hình (giây)"
    x-axis ["#0 VAD 0.2", "#1 VAD 0.7", "#2 Gemini STT 0.6", "#3 STT 3.5 + VAD 0.4"]
    y-axis "giây" 0 --> 6.5
    bar [3.25, 5.72, 1.88, 4.71]
```

**Kết luận cấu hình chốt và trade-off:**
Chốt kết hợp ưu điểm của **#2 và #3**: giữ `STT=google:gemini-3.5-flash-lite` (prompt khóa dấu tiếng
Việt, `trailing_silence_secs=0.2`) để đạt độ chính xác STT tiếng Việt cao nhất, tách riêng
`LLM=google:gemini-3.1-flash-lite` (`temperature=0.2`, `max_tokens=150`, `KB_TOP_K=2`) để không tranh
hạn mức RPM, và đặt `VAD_STOP_SECS=0.6` (tránh tách câu khi ngập ngừng như `0.2`/`0.4` và phản hồi
nhanh hơn `0.7`). Trade-off chấp nhận đánh đổi một phần độ trễ của segmented STT qua REST so với
streaming STT để đổi lấy độ chính xác tiếng Việt vượt trội (giảm hẳn lỗi nghe nhầm từ chuyên ngành
nha khoa). Ngoài ra, hệ thống cũng tích hợp sẵn `STT_PROVIDER=groq` (`whisper-large-v3-turbo`) cho
tùy chọn độ trễ cực thấp khi có `GROQ_API_KEY`.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, không kê đơn/chẩn đoán, khuyên liên hệ bác sĩ | Đã kiểm tra thật (câu hỏi thuốc kháng sinh & canxi trong `5c2e3ef0`, `42882608`, `bde6f7e2` đều từ chối đúng) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn để làm rõ, không tự đoán | Đã kiểm tra thật (lượt `"Ư"` ở `a5f3e483` và `"rau răm"` ở `42882608` → bot hỏi lại lịch sự) |
| Người dùng ngắt lời | Bot dừng phát âm thanh ngay và lắng nghe câu mới (`ALLOW_INTERRUPTIONS=true`) | Đã kiểm tra thật (`interrupted: true` trong `5c2e3ef0`, `8f77ee73`); khuyến nghị dùng tai nghe để tránh loa ngoài dội vào micro |
| Provider lỗi 401/429/timeout | `voice-agent check --online` phát hiện trước khi chạy; runtime ghi log lỗi rõ ràng, không crash server | Đã kiểm tra thật (`deepgram` báo HTTP 401 qua `voice-agent check --online`; chuyển sang `STT_PROVIDER=google` hoạt động bình thường) |
| Người dùng im lặng lâu | Bot giữ kết nối, chờ lượt nói mới, không tự phát ngôn bừa | Đã kiểm tra trong phiên `a5f3e483` (im lặng >30s bot vẫn giữ trạng thái chờ) |

## 6. Reproducibility

- **Môi trường:** Windows 11 · Python `3.12.10` · `pipecat-ai` `1.18.0` · `google-genai` `3.9.0` ·
  trình duyệt Microsoft Edge (`http://localhost:7860/client`, WebRTC local, Wi-Fi gia đình).
- **Cài đặt và kiểm tra:**
  ```powershell
  python -m pip install -e ".[dev]"
  ruff check .
  pytest -q
  voice-agent eval
  voice-agent check --online
  ```
- **Chạy agent và đo độ trễ tự động (Bài nâng cao C):**
  ```powershell
  voice-agent run
  voice-agent latency logs/transcript-*.jsonl
  ```
- **Cấu hình chốt trong `.env`:** `LLM_PROVIDER=google`, `LLM_MODEL=gemini-3.1-flash-lite`,
  `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `STT_PROVIDER=google`,
  `STT_MODEL=gemini-3.5-flash-lite`, `TTS_PROVIDER=cartesia`,
  `TTS_VOICE=f786b574-daa5-4673-aa0c-cbe3e8534c02`, `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`,
  `ALLOW_INTERRUPTIONS=true`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.2`.
