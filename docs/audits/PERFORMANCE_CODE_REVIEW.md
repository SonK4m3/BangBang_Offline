# Phase 3E · Rà soát kiến trúc tối ưu trải nghiệm chơi

Phạm vi là đọc mã nguồn và đối chiếu kỹ thuật game realtime. Các nhận định về lượng công việc đến từ đường chạy trong mã. Mức cải thiện thực tế của từng đề xuất vẫn là giả thuyết. Xếp thứ tự theo tác động có thể nhìn thấy khi chơi, độ chắc của bằng chứng trong mã và rủi ro làm lệch gameplay.

## Đường chạy hiện tại

```text
Input → dự đoán bước đi cục bộ → Sixcube qua WebSocket
      → HTML5 bridge → GATE → hàng đợi BattleService
      → mô phỏng authoritative → checkpoint và commit SQLite
      → lọc packet theo người nhận → GATE → bridge
      → parser → combat state → BattleView, HUD và audio
```

Người chơi có thể thấy ba dạng trễ khác nhau: bấm phím mà phản hồi chậm, hành động được server xác nhận muộn, hoặc khung hình bị khựng dù state vẫn tới. Đường tích hợp hiện có cho phép cải thiện từng dạng bằng các thay đổi cục bộ trong renderer, parser và persistence.

Sơ đồ tầng tương tác (self-contained, mở bằng browser): [PERFORMANCE_LAYER_MAP.html](PERFORMANCE_LAYER_MAP.html) — vẽ lại vòng input → authority → fanout → render, 5 band tầng, vị trí ba slice FE-01/02/03 và ba lane công nghệ **BUILD / BORROW / ADOPT** cho từng tầng.

## Hướng áp dụng theo tầng

| Tầng | Quan sát trong mã | Giải pháp phù hợp với BangBang | Điều kiện để giữ hành vi |
| --- | --- | --- | --- |
| UI và HUD | `app.js:render` đã gom cập nhật metadata của trận đang hoạt động tối đa mỗi 80 ms. Trong nhánh mặc định, log packet chỉ dựng bảng khi diagnostics mở. `net.js:LobbyConnection.update` vẫn tạo snapshot trước khi chuyển cho callback. | Rà đường đang dùng qua `outsideUI.update` và `BattleView.update`. Tách cập nhật HUD theo phần state thay đổi, dùng lại DOM của panel đang hiện và đọc state trận một lần trong frame khi phù hợp. Ưu tiên phản hồi khi chọn tank, bấm kỹ năng, nhận lỗi và reconnect. | Giữ chuyển phase và cập nhật lỗi tức thời. Phân biệt trạng thái đã bấm với trạng thái được server xác nhận. |
| Render CPU | `battle_view.js:frame` gọi `visualPosition` trong hàm so sánh khi sort rồi tính lại ở bước vẽ. Hàm này tạo đối tượng kết quả. | Tính pose, sort weight và tọa độ hiển thị một lần mỗi actor cho một timestamp frame. Dùng lại tại sort và draw. Sau đó xét loại sprite ngoài viewport tại bước submit, theo bounds có tính cả sprite lớn và effect. | Giữ thứ tự hiện có gồm weight, y, x và ID. Culling chỉ bỏ draw. Vòng đời effect, state, selection và audio giữ semantics hiện tại. |
| WebGL và Canvas2D | `sprite_surface.js` gọi `bufferSubData` rồi `drawArrays` cho từng sprite WebGL. Canvas2D dùng `drawImage`. Scene đã có texture warmup theo frame. | Gom các quad **liền kề** có cùng texture, blend, shader, clipping và state render. Tận dụng atlas hiện có trước khi thay pipeline asset. Áp dụng cho một nhóm sprite đồng nhất rồi mới mở rộng. | Flush khi đổi state hoặc layer, giữ thứ tự alpha, filter và Canvas2D fallback. [MDN WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices) |
| Asset và audio | `battle_assets.js` nạp, decode và warm resource. `m6_audio.js` đã có đường decode trước khi AudioContext chạy. HTTP đã có cache cho asset và hỗ trợ catalog precompressed. | Phân loại resource cần trước khi điều khiển được tank và resource trang trí có thể chuẩn bị sau. Giữ warmup có giới hạn theo frame, xem lại tài nguyên từng tank, summon và âm thanh lần đầu. Phân bổ công việc tùy chọn ra khỏi lúc vào trận. | Giữ asset cần để đọc map, actor, kỹ năng và hiệu ứng ảnh hưởng gameplay trong nhóm bắt buộc. Giữ thời điểm phát cue và chính sách AudioContext. [Chrome về long tasks](https://web.dev/articles/optimize-long-tasks) |
| Input và game feel | Bước đi C501 có dự đoán cục bộ và sửa theo server. `combat_state.js:visualPosition` nội suy motion, S1554 dừng hoặc thay thế motion. | Rà trường hợp chỉnh giật khi đổi hướng, packet đến dồn hoặc đứng gần tường. Ưu tiên làm mượt correction nhỏ ở tầng hiển thị và phản hồi UI tức thời cho thao tác đang chờ, nếu luồng hiện tại cần. Snapshot buffer kiểu game realtime là hướng nghiên cứu nếu motion từ xa vẫn giật và dữ liệu protocol phù hợp. | Giữ stop bắt buộc, teleport và các ranh giới va chạm. Server quyết định hit, damage, mana, cooldown và vị trí thực. [Valve về prediction và latency compensation](https://perso.univ-lyon1.fr/jean-claude.iehl/Public/educ/GAMA/2008/latency_compensating_methods.pdf) · [Snapshot interpolation](https://new.gafferongames.com/post/snapshot_interpolation/) |
| Parser và main thread | `sixcube.js:SixcubeStream.push` nối buffer mỗi chunk, copy frame, payload và phần đuôi sau mỗi packet. Nếu nhiều frame đi chung một chunk, đoạn đuôi có thể bị copy nhiều lần. | Dùng read cursor để duyệt các frame trong buffer, compact phần dư một lần khi cần. Bước đầu giữ ownership hiện tại của `raw` và `payload`. Rà caller giữ reference trước khi dùng view dùng chung. | Giữ wire bytes, callback order, handshake, giới hạn buffer và hành vi với frame bị tách/gộp hoặc sai length. |
| Network và fanout | `BattleService._queue_for` lọc và dựng output theo người nhận. `MultiplayerGate._send` đã gom packet trước `sendall`, hai đầu native đã bật TCP_NODELAY. Mailbox có giới hạn byte và đường resync. | Rà đường overflow, snapshot và drain để xác định biên queue từ match tới socket. Dùng lại bytes cho packet đã chứng minh giống nhau giữa người nhận. Tách trường hợp private, team, spectator và cosmetic. Xem xét ưu tiên traffic chỉ khi protocol và thứ tự cho phép. | Giữ commit-before-fanout, quyền nhận và thứ tự. Coi delta protocol, bỏ packet, thay transport hoặc congestion policy là thay đổi hợp đồng riêng. |
| Core và game logic | Một `BattleService` nhận command và tick nhiều match. `BattleArena.tick` chạy timer qua heap. `BattleMap` có cache truy vấn và đường native cho geometry. Đạn thường vẫn duyệt ứng viên và một số đường hủy quét heap. | Rà việc lặp trong scheduler và thành phần xử lý theo tick trước. Với tải nhiều đạn/summon, thử broad phase theo grid để thu hẹp ứng viên trước phép swept contact hiện có. Cân nhắc dynamic AABB tree nếu phân bố và kích thước đối tượng đòi hỏi. | Giữ đồng hồ trận, thứ tự command, time of impact, tie-break, hitbox động và replay sau restore. [Box2D Dynamic Tree](https://box2d.org/documentation/group__tree.html) |
| DB và recovery | Active match được đánh dấu dirty mỗi tick. Bản sửa đã đưa phần tạo JSON thông thường ra ngoài writer lock. `dump_arena` còn dựng snapshot phục hồi, `_persist_many` có phần dữ liệu canonical và world JSON. | Lập sơ đồ trường cố định, mutable và settlement. Ưu tiên bỏ tạo cấu trúc lặp hoặc chuẩn bị dữ liệu bất biến theo vòng đời trận. Sau đó đánh giá giảm số byte phải ghi và chính sách WAL checkpoint có giới hạn. Nếu dùng journal thay snapshot đầy đủ, thiết kế replay, compaction và rollback thành đề xuất riêng. | Giữ atomicity, khả năng đọc dữ liệu cũ và commit-before-fanout. Phân biệt checkpoint của game với checkpoint của SQLite WAL. [SQLite Write-Ahead Logging](https://www.sqlite.org/wal.html) |
| Nhiều phòng và hosting | Một worker giữ quyền sở hữu match trong bộ nhớ. Chậm ở vòng tick hoặc SQLite writer có thể ảnh hưởng các phòng cùng worker. | Trước hết rà fairness giữa room commands và giữa các room trong cùng worker. Chỉ thiết kế sharding theo room khi có yêu cầu vận hành nhiều phòng. Làm rõ routing, reconnect, ownership và transaction trước khi đổi process hoặc replica. | Giữ mỗi match có một chủ thể quyết định state, và restore được sau restart. |

## Thứ tự triển khai đề xuất

1. **Ba patch nhỏ, độc lập.** Tái sử dụng pose trong một frame, đổi parser sang read cursor, rồi rà và giảm snapshot UI không cần thiết trên đường đang dùng. Mỗi patch cần chỉ rõ các điểm giữ tương thích ở bảng trên. Ưu tiên pose và parser vì mã cho thấy công việc lặp trực tiếp.
2. **Server và DB.** Tiếp tục từ patch writer lock hiện tại. Kiểm kê phần checkpoint/state lặp, sau đó chọn thay đổi ít rủi ro nhất. Rà mailbox overflow và resync riêng trước khi đổi fanout hoặc buffer policy.
3. **Cải thiện game feel và render theo cơ chế riêng.** Feedback input và correction cục bộ đi cùng hợp đồng chuyển động. Batching sprite, asset critical-path và audio đi theo pipeline trình bày.
4. **Thiết kế riêng khi có nhu cầu.** Broad phase, delta protocol, journal và sharding có ảnh hưởng rộng. Chốt hợp đồng trước khi đưa vào phạm vi triển khai.

Dùng các kịch bản trong Phase 3E để kiểm chứng ở giai đoạn sau. Trong lượt rà soát này, tiêu chí để đưa một việc vào backlog là có đường chạy cụ thể, kỹ thuật áp dụng phù hợp và ranh giới hành vi đủ rõ. [Kế hoạch Phase 3E](../plans/PHASE_3E_PLAN.md) · [Backlog và rủi ro](PERFORMANCE_OPTIMIZATION_BACKLOG.md)

## Trạng thái lượt tài liệu (2026-12-01)

Lượt này chỉ cập nhật tài liệu; không sửa mã, không chạy benchmark và không đổi hành vi. Ba slice được chốt thứ tự làm trước:

1. **Render — tái dùng pose trong frame** (`www/html5/battle_view.js:408`): `visualPosition` đang được gọi trong comparator sort và tính lại ở bước vẽ. Slice đầu chỉ cache pose/sort key một lần cho mỗi actor trong một timestamp frame; giữ nguyên thứ tự weight → y → x → objectId và toàn bộ semantics vẽ/culling.
2. **Parser — đọc Sixcube bằng cursor** (`www/html5/sixcube.js:9`): mỗi chunk đang nối buffer mới, mỗi packet `slice` frame/payload và `slice` phần đuôi; đổi sang con trỏ đọc + compact phần dư một lần, giữ nguyên wire bytes, thứ tự callback, handshake, giới hạn buffer và hành vi frame tách/gộp/sai length.
3. **UI và cảm giác điều khiển** (`www/html5/app.js` render, `www/html5/net.js` `LobbyConnection.update`, `www/html5/battle_view.js` update): rà snapshot/HUD còn cập nhật theo packet; ưu tiên phản hồi khi đổi hướng, server sửa vị trí và lúc bấm kỹ năng, tách "đã bấm" khỏi "server xác nhận". Hit, damage, mana, cooldown và vị trí thực vẫn do server quyết định.

Theo sau là nhánh server/DB: JSON checkpoint lặp theo tick và SQLite writer (P1), rồi rà mailbox overflow → resync **trước khi** đổi fanout (P2). Collision broad phase (P3) và các thay đổi định dạng lưu, protocol hoặc tách worker theo phòng vẫn là quyết định thiết kế riêng vì ảnh hưởng phục hồi trận và quyền sở hữu state.

Code-only follow-up nằm trong cùng change set Phase 3E và **chưa có phép đo sau sửa**: `server/battle_persistence.py`, `server/multiplayer_battle.py`, `dev/bootstrap.mjs`, `dev/scenarios/cli.mjs`. Bước 1 của giai đoạn code là đo A/B trước khi chấp nhận bất kỳ patch nào; chi tiết trong [kế hoạch Phase 3E](../plans/PHASE_3E_PLAN.md).
