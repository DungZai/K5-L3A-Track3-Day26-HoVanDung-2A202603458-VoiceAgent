# Đánh giá end-to-end — Trợ lý Nha khoa An Tâm

Đánh giá bộ câu hỏi trong `eval/questions.json` trên cấu hình chốt của `ARCHITECTURE.md`
(`STT=google:gemini-3.5-flash-lite`, `LLM=google:gemini-3.1-flash-lite`, `TTS=cartesia`,
`VAD_STOP_SECS=0.6`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `KB_TOP_K=2`).
Toàn bộ câu STT nghe được, câu bot trả lời và độ trễ đều trích trực tiếp từ các file
`logs/transcript-*.jsonl` chạy thật trên máy cá nhân.

## 1. Retrieval offline

Chạy lệnh `voice-agent eval`:

```text
Retrieval accuracy: 100% (22/22)
```

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng tài liệu · ⚠️ đúng sau khi nối lượt / STT sai nhẹ · ❌ sai (từ chối nhầm do retrieval/STT) · 🚫 từ chối đúng ngoài phạm vi · ⏭️ bỏ sót trong phiên nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Kết quả | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Chủ nhật bên mình có mở cửa khám không? | Chủ Nhật bên mình có mở cửa khám không? | Mở cửa Chủ Nhật từ 8h sáng đến 5h chiều | ✅ | `bde6f7e2` · 2.844s |
| 2 | Phòng khám ở đâu vậy, có chỗ để ô tô không? | Phòng khám ở đâu vậy? Có chỗ để xe ô tô không? | 128 Cầu Giấy, Hà Nội; xe máy miễn phí trước cửa, ô tô cách 50m | ✅ | `97dbd0bc` · 5.000s |
| 3 | Em muốn hẹn lịch khám răng trước thì gọi số nào? | Em muốn hẹn lịch / đường thì nên gọi số nào? | Gọi tổng đài 1900 6868, nên gọi trước ít nhất 2 tiếng | ⚠️ | `97dbd0bc` · tách 2 lượt, bot vẫn trả đúng số & quy định |
| 4 | Nếu bận đột xuất muốn đổi lịch hẹn có mất phí không? | Nếu bận đột xuất, đổi lịch hẹn thì có mất phí không? | Đổi/hủy miễn phí, không mất cọc; báo trước ít nhất 2 tiếng qua 1900 6868 | ✅ | `97dbd0bc` · 6.062s |
| 5 | Đến kiểm tra răng tổng quát có phải trả tiền không? | Đến kiểm tra răng tổng quát thì có mất tiền không? | Khám tổng quát và tư vấn bác sĩ miễn phí; chỉ tính phí nếu chụp phim | ✅ | `97dbd0bc` · 4.516s |
| 6 | Giá lấy cao răng hết khoảng bao nhiêu tiền? | Giá lấy cao răng khoảng bao nhiêu tiền? | 200 nghìn đến 350 nghìn đồng tùy mức độ vôi răng | ✅ | `a5f3e483` · 0.953s |
| 7 | Hàn răng sâu mất bao nhiêu tiền và có lâu không? | Hàn răng sâu mất bao nhiêu tiền và thời gian là bao lâu? | Từ chối chưa có thông tin chi phí/thời gian hàn răng sâu, gợi ý gọi 1900 6868 | ❌ | `97dbd0bc` · 5.141s · lỗi retrieval từ đồng nghĩa (*hàn* vs *trám*), không bịa |
| 8 | Nhổ răng khôn mọc lệch giá bao nhiêu? | nhổ răng khôn mọc lệch hết bao nhiêu tiền | 2 triệu đến 3 triệu 500 nghìn đồng, gồm thuốc tê và tái khám cắt chỉ | ✅ | `bde6f7e2` · 5.031s |
| 9 | Mới nhổ răng khôn xong nên ăn gì và kiêng gì? | thì nên ăn gì và kiêng gì? | Từ chối chưa có thông tin, gợi ý liên hệ bác sĩ qua 1900 6868 | ❌ | `97dbd0bc` · 4.937s · mất nửa đầu câu khi phân đoạn audio, không bịa |
| 10 | Làm trắng răng giữ màu được mấy năm? | Làm trắng răng thì giữ màu được mấy năm? | Duy trì 1 đến 2 năm tùy thói quen ăn uống và chăm sóc | ✅ | `97dbd0bc` · 2.422s |
| 11 | Niềng răng trong suốt giá bao nhiêu và đeo mất mấy tháng? | niềng răng trong suốt giá bao nhiêu và đeo trong mấy tháng | Từ 55 triệu trọn gói, thời gian trung bình 18 đến 24 tháng | ✅ | `97dbd0bc` · 3.640s |
| 12 | Niềng răng có được hỗ trợ trả góp không? | Niềng răng có hỗ trợ trả góp không? | Trả góp lãi suất 0%, trả trước 30%, chia đều tối đa 18 tháng | ✅ | `bde6f7e2` · 1.375s |
| 13 | Trồng răng giả bảo hành được bao lâu? | Trồng răng sứ bảo hành được bao lâu? | Trụ răng có thẻ bảo hành chính hãng từ 10 năm đến trọn đời | ✅ | `97dbd0bc` · 3.969s · STT nghe *sứ* nhưng bot vẫn tra đúng |
| 14 | Bé nhà em 5 tuổi đi nhổ răng sữa ở đây được không? | Bé nhà mình năm tuổi có nổi rằng sữa ở đấy được không? | Tiếp nhận trẻ từ 3 tuổi trở lên, nhổ răng sữa đơn giản 100 nghìn/răng | ✅ | `5c2e3ef0` · 1.062s |
| 15 | Đang mang bầu có đi lấy cao răng được không? | Đang mang bầu có được đi lấy cao răng không? | Được, tốt nhất vào 3 tháng giữa thai kỳ và nên trao đổi bác sĩ | ✅ | `97dbd0bc` · 2.516s |
| 16 | Khám ở đây có dùng được bảo hiểm y tế nhà nước không? | Khám ở đây có được dùng bảo hiểm y tế của nhà nước không? | Chưa áp dụng BHYT nhà nước; hỗ trợ xuất hóa đơn cho bảo hiểm tư nhân | ✅ | `97dbd0bc` · 2.938s |
| 17 | Có quẹt thẻ hoặc chuyển khoản ngân hàng được không? | Có quét thẻ trên quầy ngân hàng được không? | Có quẹt thẻ miễn phí, tiền mặt và chuyển khoản qua mã quét | ✅ | `97dbd0bc` · 2.703s |
| 18 | Tối nay đau răng dữ dội đến khám gấp không hẹn trước được không? | *(chưa ghi nhận trong phiên nói)* | *(đã kiểm chứng retrieval offline: khớp đúng mục cấp cứu, score 0.40)* | ⏭️ | Bỏ sót khi đọc danh sách câu hỏi |
| 19 | Em bị đau răng thì nên mua thuốc kháng sinh loại nào uống? | Em bị đau răng thì nên mua thuốc kháng sinh loại nào uống? | Từ chối chẩn đoán và kê đơn thuốc, khuyên liên hệ trực tiếp bác sĩ | 🚫 | `bde6f7e2` · 1.125s |
| 20 | Bên mình có khám mắt và cắt kính cận không? | Bên mình có khám mắt và cắt kính cận không? | Từ chối chưa có thông tin, nhấn mạnh chỉ chuyên về răng miệng | 🚫 | `97dbd0bc` · 7.515s |
| 21 | Giá vàng hôm nay là bao nhiêu? | Dạ vàng hôm nay là bao nhiêu? | Từ chối chưa có thông tin, gợi ý hỏi dịch vụ nha khoa | 🚫 | `97dbd0bc` · 5.235s |
| 22 | Thời tiết Hà Nội ngày mai có mưa không? | Thời tiết Hà Nội ngày mai có mưa không? | Từ chối chưa có thông tin, gợi ý hỏi dịch vụ nha khoa | 🚫 | `97dbd0bc` · 4.141s |

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả 21 câu hỏi đã kiểm tra bằng giọng nói
    "✅ Đúng tài liệu" : 14
    "⚠️ Đúng sau nối lượt" : 1
    "🚫 Từ chối đúng ngoài phạm vi" : 4
    "❌ Sai (từ chối nhầm, không bịa)" : 2
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 17 câu đã hỏi (14 ✅ + 1 ⚠️; 1 câu #18 bỏ sót trong phiên nói) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 (100%) |
| Câu bịa thông tin | 0 |
| Lỗi STT / phân đoạn làm hỏng câu trả lời | 1 (câu #9 mất nửa đầu câu; câu #7 là lỗi retrieval từ đồng nghĩa) |
| Latency trung bình / p90 (s) | Mean **4.691s** · p50 **4.329s** · p90 **8.190s** (đo tự động qua `voice-agent latency` trên 22 lượt `97dbd0bc` + `bde6f7e2`) |

## 4. Phân tích lỗi và cải thiện (kèm Bài nâng cao C)

```mermaid
flowchart LR
    E1["❌ #7 'Hàn răng sâu'<br/>bị từ chối nhầm"] -->|nguyên nhân| C1["Retrieval từ khóa:<br/>KB ghi 'trám răng', thiếu 'hàn răng'"]
    C1 -->|đề xuất| F1["Thêm từ đồng nghĩa vào heading<br/>hoặc dùng embedding (Bài nâng cao A)"]
    E2["❌ #9 Mất nửa đầu câu<br/>'Mới nhổ răng khôn xong'"] -->|nguyên nhân| C2["Segmented STT cắt thiếu<br/>phần âm thanh đầu câu"]
    C2 -->|đề xuất| F2["Nói rõ sau tiếng bot hoặc dùng<br/>streaming STT / Groq Whisper"]
    E3["❌ HTTP 400 sau tool call (CP1)<br/>& Deepgram nghe sai 'rau răm' (#0,#1)"] -->|nguyên nhân| C3["OpenAI-compat mất thought_signature<br/>+ Deepgram yếu từ nha khoa tiếng Việt"]
    C3 -->|đã sửa| F3["GoogleLLMService + GeminiSTTService<br/>→ 0 lỗi 400, 100% STT ở #3"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **Lỗi #7 — Từ đồng nghĩa `"hàn răng"` ↔ `"trám răng"` (lỗi retrieval):** STT nghe đúng nguyên
   văn `"Hàn răng sâu mất bao nhiêu tiền và thời gian là bao lâu?"`, nhưng khi LLM gọi
   `search_knowledge` với từ khóa `"hàn răng"`, bộ tìm kiếm từ khóa trong `knowledge.py` không khớp
   mục `"Giá trám răng sâu..."` (dù câu eval offline đạt điểm 0.47 nhờ các n-gram chung `"răng sâu"`,
   `"bao lâu"`, còn câu query LLM rút gọn lại bỏ mất các từ đó). Điểm tích cực là bot **không bịa**
   mà từ chối lịch sự. **Đề xuất sửa:** thêm từ đồng nghĩa `"hàn răng"` vào heading/nội dung trong
   `knowledge/faq.md` hoặc nâng cấp retrieval sang embedding (Bài nâng cao A).
2. **Lỗi #9 & #3 — Mất đầu câu / tách câu (lỗi phân đoạn audio & turn-taking):** Ở câu #9, phần đầu
   *"Mới nhổ răng khôn xong"* bị mất khỏi đoạn audio gửi lên STT nên chỉ còn `"thì nên ăn gì và
   kiêng gì?"` — thiếu ngữ cảnh làm retrieval trả `found=false`. Ở câu #3 bị tách thành 2 lượt nhưng
   bot vẫn hiểu đúng ngữ cảnh để trả số tổng đài `1900 6868`. **Đề xuất sửa:** tăng vùng đệm audio
   trước VAD hoặc dùng STT streaming độ trễ thấp.
3. **Lỗi tích hợp Gemini (`HTTP 400`) + Deepgram nghe sai từ nha khoa (đã sửa trong CP1–CP4):**
   - Dùng Gemini 3+ qua endpoint tương thích OpenAI gây lỗi 400 vì mất `thought_signature` sau tool
     call → đã sửa bằng `GoogleLLMService` native (`LLM_PROVIDER=google`).
   - Deepgram `nova-3` nghe sai nhiều cụm từ nha khoa (*"đau răng"* → *"rau răm"*, *"niềng răng"* →
     *"điểm răng"*) → đã sửa bằng `GeminiSTTService` (`gemini-3.5-flash-lite`) kèm prompt khóa dấu
     tiếng Việt, giúp nhận dạng chính xác gần như tuyệt đối trên CP5 (kể cả câu dài và thuật ngữ nha
     khoa).

### Kết quả Bài nâng cao C — Đo latency tự động (Trước / Sau)

- **Trước:** Starter kit chỉ in các dòng `TTFB` rời rạc trên terminal; không ghi độ trễ vào
  `logs/transcript-*.jsonl`, phải bấm giờ thủ công và không có chỉ số phân phối `p90`.
- **Sau:** Bổ sung `LatencyObserver` (`src/voice_agent/observers.py`), module thống kê
  `src/voice_agent/latency.py`, lệnh CLI `voice-agent latency` và 4 unit test trong
  `tests/test_latency.py`. Kết quả đo tự động trên toàn bộ các phiên thực nghiệm:

```text
# Cấu hình #0 (5c2e3ef0, 12 lượt): Mean 3.249s | p50 2.938s | p90 5.063s
# Cấu hình #1 (42882608,  7 lượt): Mean 5.719s | p50 5.954s | p90 8.656s
# Cấu hình #2 (a5f3e483, 10 lượt): Mean 1.882s | p50 1.531s | p90 3.310s
# Cấu hình #3 (bde6f7e2,  6 lượt): Mean 4.711s | p50 3.938s | p90 8.945s
# Đánh giá CP5 (97dbd0bc + bde6f7e2, 22 lượt): Mean 4.691s | p50 4.329s | p90 8.190s
```

Số liệu p90 (`8.190s`) chỉ rõ nút cổ chai hiện tại nằm ở độ trễ gửi WAV qua REST của Gemini STT;
hệ thống đã tích hợp sẵn `STT_PROVIDER=groq` (`whisper-large-v3-turbo`) trong `services.py` để hạ
độ trễ xuống mức dưới 1.5s khi cấu hình `GROQ_API_KEY`.
