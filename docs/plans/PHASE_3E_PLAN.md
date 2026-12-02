# Phase 3E.1 performance and scalability audit

Date: 2026-12-01 (Asia/Saigon). The developer subsequently authorized a code-only optimization follow-up.

## Scope and evidence

1. Trace the shared-room worker, input queues, arena, persistence, replication, browser, and deployed runtime boundaries. Record the nominal cadence and the observed cadence separately.
2. Run real BattleService with isolated SQLite backups and synthetic, authenticated-profile state. Use one human with the minimum opponent bot for the one-player cases and the requested human count for the other cases. All clients in this lane are mailbox consumers. No network listener or browser runs in this lane.
3. Run the Windows browser harness in a separate measurement lane over the actual HTTP, WebSocket, Sixcube, and shared-match path. Profile one renderer while driving inputs with Chromium DevTools. Compare WebGL and Canvas2D when the host provides both. Keep the trace local.
4. Collect staged Railway evidence when the exact service and private test environment become available. Compare the actual image, mounted volume, bridge, RTT, and target browser before attributing the reported incident.
5. Check scenario status, observed casts, cleanup, and the unchanged H1 acceptance flow. Classify findings by layer and evidence strength. Present the evidence and backlog for developer approval.

| Case | Human players | Measured window | Input pattern |
| --- | ---: | ---: | --- |
| `perf-idle-1` | 1 | 12 s | No human input. The supported shared room has an opposing bot. |
| `perf-skill-1` | 1 | 15 s | One human submits scheduled basic and skill requests with the bot present. |
| `perf-combat-2` | 2 | 15 s | Staggered casts across opposing camps. |
| `perf-combat-5` | 5 | 15 s | Staggered casts, 3v2. |
| `perf-combat-10` | 10 | 15 s | Staggered casts, 5v5. |
| `perf-burst-10` | 10 | 15 s | Five synchronized waves. First wave requires a matching committed cooldown response for all ten senders. |
| `perf-sustained-10` | 10 | 75 s | Staggered casts, 5v5. Short steady-load window for cadence and resource trend. |
| `perf-overhead-10` | 10 | 15 s | Same burst with the per-stage probes off. |
| `perf-browser-2` | 2 | ~10 s per window | Idle, light combat, instrumented combat and traced combat through real clients. |

## Acceptance and boundaries

- The burst gate requires committed responses from all ten actors. Queue acceptance alone counts as ingress.
- Preserve public bindings, authoritative rules, compatible wire layouts, transaction/recovery behavior, and existing H1 assertions. Benchmark starting positions and diagnostic instrumentation live under `dev/`.
- Retain timing distributions and counts, platform details, workload settings, and failed-run evidence. Identify the measurement boundary for packet, latency, frame, CPU and I/O data.
- Production and browser 10-player gaps have a handoff with exact collection steps in the [audit](../audits/PERFORMANCE_AUDIT.md). Local success does not set a Railway capacity target.
- The follow-up addresses writer lock occupancy, snapshot filtering, and empty fanout. Budget targets, deployment attribution, and remaining optimization decisions depend on private Railway and client evidence.

See the [baseline](../audits/SCALABILITY_BASELINE.md) and [optimization backlog](../audits/PERFORMANCE_OPTIMIZATION_BACKLOG.md).

## Kế hoạch triển khai backlog

Thứ tự cập nhật theo yêu cầu mới nhất là [rà mã và kiến trúc theo từng tầng](../audits/PERFORMANCE_CODE_REVIEW.md), rồi chọn các thay đổi cục bộ. Phần đo local và Railway bên dưới là kế hoạch kiểm chứng cho giai đoạn sau. Ba ứng viên triển khai đầu tiên là dùng lại pose trong một frame, đọc buffer Sixcube bằng cursor, và thu hẹp snapshot hoặc cập nhật HUD trên đường đang dùng. Giữ nhánh SQLite làm luồng server riêng vì có ảnh hưởng đến recovery.

Bản sửa hiện tại đã chuyển phần tạo JSON cho checkpoint thông thường ra trước khi lấy SQLite writer lock, rút gọn lọc snapshot và bỏ vòng lặp fanout khi không có packet. Chưa có phép đo sau sửa. Lượt burst Linux trước sửa có persistence median 23,84 ms, room tick median 2,68 ms và 18,3 Hz thực tế. Kết quả giữa các lượt dao động lớn và môi trường Docker gặp lỗi lưu trữ, nên cần lập lại cặp đo trước/sau. [Baseline và giới hạn phép đo](../audits/SCALABILITY_BASELINE.md)

| Thứ tự | Hạng mục | Điều kiện bắt đầu | Kết quả bàn giao | Ước lượng |
| --- | --- | --- | --- | --- |
| 1 | Đo baseline đối chứng và bản sửa hiện tại | Máy đo và ổ lưu trữ ổn định | Bảng A/B local, artifact theo run ID, quyết định giữ hoặc chỉnh bản sửa | 0,5–1 ngày |
| 2 | P0. Tái hiện 5v5 trên Railway staging | Có quyền với service staging, image và volume phù hợp | Timeline từ input đến frame hiển thị và phân bổ thời gian theo tầng | 1–2 ngày sau khi có quyền |
| 3 | P1. JSON checkpoint và SQLite | Có số liệu tách được chi phí encode, writer lock và commit | Mỗi tối ưu có số đo riêng và bằng chứng về tính toàn vẹn dữ liệu | 2–5 ngày mỗi hạng mục |
| 4 | P2. Fanout, renderer, parser và audio | Có trace chỉ ra phần chi phí đáng kể tương ứng | Patch theo từng tầng, kết quả đối chứng và kiểm tra tương thích | 2–7 ngày mỗi hạng mục |
| 5 | P3. Collision và nhiều phòng | Có tải đại diện cho thấy collision hoặc cạnh tranh giữa các phòng là nút thắt | Prototype có số đo và quyết định có triển khai tiếp hay không | 3–6 ngày cho collision, 1–2 tuần cho thiết kế nhiều phòng |

Có thể chuẩn bị staging song song với đo local. Chạy các lượt A/B tuần tự trên cùng máy. Chọn nhánh P1 hoặc P2 tiếp theo theo kết quả staging. Các ước lượng dùng để xếp thứ tự và chưa bao gồm thời gian chờ quyền truy cập hoặc duyệt thay đổi kiến trúc.

### 0. Ba slice ưu tiên (lượt tài liệu 2026-12-01)

Lượt này chỉ cập nhật tài liệu. Ba thay đổi dưới đây được chọn từ [rà soát kiến trúc](../audits/PERFORMANCE_CODE_REVIEW.md) vì có đường chạy rõ trong mã; mỗi slice phải có baseline và số đo sau sửa trước khi nhận.

| ID | Tầng | Điểm sửa | Thay đổi dự kiến | Nghiệm thu / giữ tương thích |
| --- | --- | --- | --- | --- |
| FE-01 | Render | `www/html5/battle_view.js:408` (sort gọi `visualPosition`), nhánh `drawActor` phía dưới | Tính pose + sort key một lần cho mỗi actor trong một timestamp frame, dùng lại ở sort và vẽ | Cùng thứ tự weight → y → x → objectId và cùng layer/alpha; so screenshot WebGL + Canvas2D; frame p95 cải thiện có lặp lại. Không đổi state. |
| FE-02 | Parser/main thread | `www/html5/sixcube.js:9` (`push`) | Con trỏ đọc frame từ buffer + compact phần dư một lần thay cho nối buffer và nhiều `slice` mỗi packet | Wire bytes không đổi; callback order; frame tách/gộp; sai length/buffer overflow giữ hành vi; `tests/node/test_frames.test.mjs` pass. Bước đầu giữ nguyên ownership `raw`/`payload`. |
| FE-03 | UI / game feel | `www/html5/app.js` render, `www/html5/net.js` `LobbyConnection.update`, `www/html5/battle_view.js` update, `www/html5/combat_state.js` visual | Rà snapshot/HUD còn cập nhật theo packet; dùng lại DOM panel; ưu tiên phản hồi đổi hướng, server correction và lúc bấm kỹ năng | Chuyển phase/lỗi tức thời; phân biệt "đã bấm" với "server xác nhận"; hit/damage/mana/cooldown/vị trí thực vẫn do server quyết định. |

Nhánh sau FE-01..03 theo thứ tự trong bảng dưới: P0 staging evidence → P1 JSON checkpoint/SQLite → P2 fanout/renderer/parser/audio → P3 collision/nhiều phòng. Riêng **mailbox overflow → resync** phải được rà trước khi đổi fanout; thay đổi định dạng lưu, protocol hoặc tách worker theo phòng cần quyết định thiết kế riêng.

Code-only follow-up nằm trong cùng change set Phase 3E (`server/battle_persistence.py`, `server/multiplayer_battle.py`, `dev/bootstrap.mjs`, `dev/scenarios/cli.mjs`) và **chưa có phép đo sau sửa**; bước 1 của giai đoạn code là cặp đo baseline/after trước khi chấp nhận.

Kế hoạch chi tiết cho ba slice (đo baseline, thiết kế, gate, rollback): [FE_SLICES_PLAN.md](FE_SLICES_PLAN.md).

### 1. Đo bản sửa hiện tại

1. Ghi revision đối chứng và diff của bản ứng viên. Dùng đúng một phiên bản harness cho cả hai, cùng Python, backend, loại ổ, chế độ SQLite, bản đồ, đội hình và lịch cast. Tạo DB tách biệt mới cho mỗi lượt. Kiểm tra dung lượng ổ trước khi bắt đầu.
2. Chạy hai kịch bản dưới đây ở mỗi phiên bản. Chạy xen kẽ đối chứng và ứng viên, đề xuất ba cặp mỗi kịch bản để thấy độ dao động. Dùng `perf-overhead-10` để đối chiếu chi phí instrumentation khi đo burst. Giữ báo cáo full và light riêng theo cấu hình.

   ```powershell
   npm run scenario:run -- perf-burst-10
   npm run scenario:run -- perf-sustained-10
   npm run scenario:run -- perf-overhead-10
   ```

3. Ghi tick Hz, tỷ lệ vượt 20 ms, cycle p50/p95/p99, queue wait, thời gian encode, thời gian giữ writer lock, SQLite commit, I/O và độ trễ quan sát phản hồi ở mailbox. Bổ sung mốc trước/sau `BEGIN IMMEDIATE` và `COMMIT` vào harness nếu thiếu để đo đúng mục tiêu của patch. Tách thời gian chờ lấy lock và thời gian giữ lock.
4. Chỉ so các cặp có cùng tải và điều kiện. Xác nhận đủ 10 phản hồi đã commit trong đợt đầu, lưu số input được chấp nhận, workload thực tế, lỗi và mức độ cleanup. Khi chênh lệch nằm trong độ dao động giữa các lượt, ghi kết quả chưa đủ kết luận.

**Nghiệm thu.** Bảng A/B kèm run ID, revision và cấu hình. Có thể quyết định giữ bản sửa nếu thời gian giữ lock giảm có lặp lại và các chỉ số tick, độ trễ và tải tương ứng ổn định. Nếu vẫn thấy commit chiếm phần lớn đuôi latency, chuyển trọng tâm sang P1 SQLite.

### 2. P0. Railway staging và trình duyệt thật

1. Xác định deployment, image digest, region, backend native/Python, thiết bị và trình duyệt gặp lag, map, đội hình, chuỗi cast và thời điểm sự cố nếu có. Dùng staging riêng với tài khoản thử, volume dùng một lần, thông số runtime gần sự cố và telemetry riêng tư.
2. Chạy 5v5 thường, burst đồng thời, tải kéo dài và một lượt có client đọc chậm có kiểm soát để quan sát hàng đợi socket. Chạy thêm một lượt có một người xem thật nếu cần đo chi phí spectator. Ghi riêng số kết nối người chơi và người xem. Dùng máy tạo tải riêng khi đo một trình duyệt có GPU. `perf-browser-2` chỉ dùng kiểm tra harness local.
3. Ghi dấu thời gian tại ingress, dequeue, encode, commit, publish, GATE send, bridge write, client decode, áp dụng state và frame hiển thị nếu đo được. Dùng correlation ID trong trace. Tính độ trễ end-to-end từ cùng đồng hồ client khi có thể. Ghi sai số đồng bộ nếu ghép timestamp giữa các máy.
4. Ghi CPU/quota/throttling, RSS, I/O, kích thước WAL, tình trạng dung lượng ổ, socket queues, RTT, packet/byte amplification, frame-time p95/p99, long tasks, GC và draw calls. Chốt trước viewport, GPU, trạng thái audio và mục tiêu latency/frame-time với developer theo thiết bị và region đã chọn. [Cách lấy số liệu Railway và browser](../audits/PERFORMANCE_AUDIT.md)

**Nghiệm thu.** Kịch bản tái hiện được và timeline đủ để chọn chi phí nào cần tối ưu trước. Nếu staging chưa tái hiện hiện tượng, ghi phần khác biệt về tải và môi trường, tiếp tục dùng kết quả local cho các giả thuyết local.

### 3. P1. Checkpoint JSON và SQLite

| Hạng mục | Cách làm | Nghiệm thu và rollback |
| --- | --- | --- |
| Tạo checkpoint và JSON | Đo riêng arena extraction, graph encoding, canonical/member JSON và số byte. Xác định trường nào thực sự đổi theo tick. Thử bỏ tạo cấu trúc lặp hoặc tái sử dụng phần ổn định khi lập được đầy đủ các đường invalidation. Xử lý riêng ranked settlement vì state phụ thuộc transaction. | Encode p95 và allocation giảm trên cùng workload. So state sau decode/restore, reconnect, replay và settlement. Giữ bản sửa nhỏ, có thể revert độc lập. |
| SQLite và WAL | Đo riêng writer wait, thời gian giữ lock, SQL, commit, checkpoint WAL và bytes ghi. Quan sát tương quan giữa stall và I/O/quota. Trên volume dùng một lần, thử giảm số byte hoặc phần dữ liệu phải ghi trong mỗi transaction mà vẫn ghi đủ state cần cho phục hồi. Đo từng biến riêng. | Commit p95/p99 hoặc I/O giảm có lặp lại. Kiểm tra commit lỗi, dừng tiến trình tại các điểm ghi, phục hồi và rank settlement nguyên tử. Nếu đề xuất đổi định dạng hoặc schema, bổ sung phương án tương thích và rollback trước khi triển khai. |

Giữ tick có hiệu lực như cũ, SQLite durability theo hợp đồng hiện tại và chỉ publish sau commit thành công. Dùng `npm run verify` trong giai đoạn nghiệm thu đã được thống nhất để kiểm tra lifecycle và restart trên DB cô lập, kèm các tình huống lỗi riêng cho phần persistence thay đổi. [Luồng verify và H1](../DEVELOPMENT.md)

### 4. P2. Fanout, renderer, parser và audio

| Hạng mục | Cách làm | Nghiệm thu |
| --- | --- | --- |
| Fanout và frame encoding | Nếu profile 10 socket chỉ ra chi phí đáng kể, đo riêng `_fanout`, per-viewer filters, encoding và socket write. Thử dùng lại immutable bytes cho packet giống nhau trong cùng đợt đã commit. Giữ nhánh encode riêng khi packet phụ thuộc team, màn hình, skin hoặc recipient. | CPU encode hoặc fanout p95 giảm. So byte, thứ tự và quyền nhận của từng loại client, kể cả reconnect, spectator và settlement. Chạy lại lượt client đọc chậm để kiểm tra queue/backpressure. |
| Renderer | Chạy foreground WebGL và Canvas2D theo cùng scene, GPU và viewport. Dựa vào trace để chọn giữa giảm sprite submission, gom draw tương thích theo atlas/blend trong cùng layer, hoặc dùng lại vị trí tính trong một frame. Áp dụng từng thay đổi riêng. | Frame p95/p99, missed frames hoặc draw calls cải thiện trên thiết bị đích. So ảnh theo mốc với effect, skin, HUD, thứ tự layer và fallback. |
| Parser, GC và audio | Gắn mốc nhận chunk, dispatch, allocation/GC và audio vào cùng trace. Tách cold start với lượt đã warm. Chỉ giảm copy hoặc dùng lại buffer khi xác định rõ vòng đời. Chỉ đổi chuẩn bị audio nếu phần decode hoặc gọi audio trùng spike. | Thời gian dispatch, GC pause hoặc audio spike giảm theo nguồn đã xác định. Kiểm tra frame bị tách/gộp, thứ tự nhận, reconnect, bộ nhớ qua nhiều lượt, mute/unmute và thời điểm phát hiệu ứng. |

### 5. P3. Collision và nhiều phòng

| Hạng mục | Cách làm | Nghiệm thu |
| --- | --- | --- |
| Collision broad phase | Dựng kịch bản nhiều đạn hoặc summons, đo số ứng viên và thời gian contact. Khi số liệu cho thấy collision chi phối, thử giảm ứng viên bằng lọc không gian trên một đường xử lý. Chạy đối chứng cùng seed và lịch input. | Giảm chi phí collision ở tải cao và giữ hiệu năng tải thấp. So hit target, thời điểm va chạm, tie-break, proxy rectangles, vật cản di động, đồng minh, backend native và replay sau restore. |
| Cạnh tranh giữa các phòng | Chạy một phòng đối chứng, sau đó nhiều phòng có tải tương đương. Tăng tải một phòng và đo tác động lên phòng yên tĩnh. Phân biệt trễ scheduler, CPU và SQLite writer. Khi nghẽn ở worker, đánh giá phương án giữ quyền sở hữu một phòng và thứ tự commit trước khi thử tách worker. | Đo được độ trễ liên phòng và biết giới hạn áp dụng. Prototype phải giữ fairness, reconnect routing, data ownership, shutdown và bảo đảm persistence. Thay đổi bố trí worker hoặc replica cần quyết định thiết kế riêng. |

### Tiêu chí chốt từng hạng mục

- Mỗi patch có phạm vi riêng, baseline, số liệu sau sửa, trace và cách revert. Chỉ nhận số đo từ môi trường cô lập đã xác nhận cleanup.
- Giữ tương thích wire protocol, mô phỏng authoritative, commit-before-fanout và H1. Đánh giá cả chi phí dịch chuyển sang tầng khác, ví dụ giảm CPU nhưng tăng I/O hoặc giảm draw calls nhưng làm sai thứ tự layer.
- Chốt ngân sách tick theo cadence 20 ms hiện tại. Chốt mục tiêu latency và frame-time theo triển khai và thiết bị ở P0. Mỗi báo cáo ghi rõ trạng thái đạt, chưa đạt, chưa đủ số liệu hoặc đang thiếu điều kiện.
- Khi đến giai đoạn kiểm chứng, đo đối chứng bản sửa hiện tại và các patch đã chọn theo từng tầng. Kết quả dùng để quyết định mức ưu tiên giữa tối ưu encode, giảm write I/O và các nhánh client hoặc network.
