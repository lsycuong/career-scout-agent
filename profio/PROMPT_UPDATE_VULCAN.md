# PROMPT: Điều Chỉnh `F:\xampp\htdocs_vulcan` Đúng Hiện Trạng Sang Đa Lĩnh Vực (Web, App, Game, Software, AI)

> `htdocs_vulcan` hiện đã có sẵn i18n (`EN`/`VI`), `QuickNeedBar`, `SITE_CONFIG` và `/api/contact`. Prompt này hướng dẫn agent chỉnh đúng phần còn thiếu mà không phá vỡ cấu trúc hiện có.

---

```markdown
Nhiệm vụ: Cập nhật nội dung và cấu trúc dữ liệu trong `F:\xampp\htdocs_vulcan` (`src/data/site-data.ts`, `src/data/i18n-content.ts`, `src/config/site.ts`) để phản ánh đúng phạm vi sản phẩm thực tế — bao gồm **Web/SaaS**, **Desktop/Mobile App & Phần mềm**, **Game (Godot C# / Web Multiplayer)**, **Tools & AI Automation** — đồng thời giữ nguyên văn phong điềm tĩnh, kỷ luật của studio.

## YÊU CẦU CHỈNH SỬA CỤ THỂ
1. **Không phá cấu trúc đã có:**
   - Giữ nguyên hệ thống theme (`#f4f3f1`, `#0a1717`, `#006666`, `#00e0dd`), font, hệ thống `i18n` (`VI`/`EN`), `QuickNeedBar`, `/api/contact` và `/admin/inquiries`.

2. **Mở rộng `SERVICES` & `SERVICES_EN` từ 3 lên 4 trụ cột rõ ràng:**
   - `01`: **Websites, UI/UX & Focused Tools** (Landing page, Figma-to-Code, bots, crawlers, audit/fix).
   - `02`: **Web Apps, SaaS & Custom Software** (SaaS billing, admin consoles, desktop/mobile apps & internal software).
   - `03`: **Games & Real-Time Interactive Systems** (Godot 4 .NET/C# games, custom shaders, multiplayer WebSocket/TCP Lockstep, live-stream interactive experiences).
   - `04`: **Applied AI & Workflow Automation** (Grounded RAG assistants, multi-agent pipelines, browser automation, API orchestration).

3. **Cập nhật `QUICK_NEEDS`, `CAPABILITY_MATRIX` và `ProjectCategory` (cả VI & EN):**
   - Trong `QUICK_NEEDS` / `QUICK_NEEDS_EN`: bổ sung thêm chip **Desktop & Mobile App** (hoặc gộp gọn vào nhóm Software & App) bên cạnh `Interactive / Game`.
   - Trong `CAPABILITY_MATRIX` & `SECONDARY_CAPABILITY_MATRIX`: bổ sung `GODOT / C#` (Game Engine & Shaders) và `DESKTOP / MOBILE` (Cross-platform Apps) thay cho các ô trùng lặp.
   - Chuẩn hóa `ProjectCategory`: thay `"Thương mại & Du lịch"` bằng `"Apps & Software"` (hoặc `"Desktop & Mobile"`) cho đồng bộ cả EN/VI.

4. **Thay 6 dự án placeholder (`PayLedger`, `ArenaSync`, `FlowMind`, `PulseOps`, `VelaStay`, `ScrapeForge`) bằng dự án thật trong `F:\xampp\htdocs_timviec\profio\MASTER_TRUTH.md`:**
   - Đưa vào **Solifyn Payment Platform**, **Aether Crown (Godot 4.7 C# RTS)**, **Bolac Online (Lockstep & WebSocket)**, **TikTok Live Interactive Game**, **Multi-Persona Job Hunter Agent**, và **Autonomous Campaign Agent (36Flow)**.
   - Giữ trường `liveDemoUrl`, `repoUrl`, `caseStudyUrl`, `demoStatus` để gắn link GitHub/Releases thật ngay khi public xong.

5. **Kiểm chứng:**
   - Chạy `npm run lint` và `npm run build` tại `F:\xampp\htdocs_vulcan`, đảm bảo build thành công 0 lỗi.
```
