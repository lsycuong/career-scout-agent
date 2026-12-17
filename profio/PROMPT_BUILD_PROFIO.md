# PROMPT: Xây dựng Portfolio Cá Nhân Chuẩn Open-Source UI (Không Tự Chế Giao Diện)

> Copy toàn bộ prompt bên dưới vào một session AI mới (Claude Code / Cursor / Antigravity) khi bắt đầu dựng repo Portfolio cá nhân.

---

```markdown
Nhiệm vụ: Xây dựng website Portfolio cá nhân cho **Le Sy Cuong** (tại thư mục dự án mới, ví dụ `F:\xampp\htdocs_profio`) dựa hoàn toàn trên dữ liệu thật trong `F:\xampp\htdocs_timviec\profio\MASTER_TRUTH.md`.

## RÀNG BUỘC CỨNG VỀ GIAO DIỆN (TUYỆT ĐỐI KHÔNG TỰ CHẾ UI)
1. **Không tự bịa layout hay "AI-slop design" (gradient tím lòe loẹt, card bo tròn vô nghĩa, icon ngập màn hình).**
2. Chọn **CHÍNH XÁC 1** trong 2 hướng nền tảng open-source đã kiểm chứng dưới đây (hãy kiểm tra và cài đặt thực tế trước khi code):
   - **Hướng A (Khuyên dùng — Gọn, chuẩn Vercel/Bento hiện đại):** Clone hoặc dựng trên nền **`magicuidesign/portfolio`** (Next.js + Tailwind + Shadcn UI + Magic UI) hoặc **`leerob/site`** (Vercel minimalist typography), đồng thời cài và đọc skill **`nextlevelbuilder/ui-ux-pro-max-skill`** (`npx skills` / clone về tham chiếu) + lấy component chuẩn từ **`21st.dev` / `shadcn/ui`** (`npx shadcn@latest add ...`).
   - **Hướng B (Editorial Studio tối giản):** Tái sử dụng hệ thống design tokens, typography (`Plus Jakarta Sans`, `Be Vietnam Pro`, `JetBrains Mono`) và palette (`#f4f3f1`, `#0a1717`, `#006666`) trực tiếp từ `F:\xampp\htdocs_vulcan` (chỉ lấy hệ thống UI, thay toàn bộ nội dung sang cá nhân).
3. Chỉ định rõ ngay đầu câu trả lời bạn đã lấy nền tảng/skill open-source nào và tuân thủ đúng tokens của nó từ đầu đến cuối.

## YÊU CẦU KIẾN TRÚC & NỘI DUNG
1. **Định vị & Giọng văn:**
   - Ngôi thứ nhất cá nhân ("I / Le Sy Cuong"), **điềm tĩnh, súc tích, chuyên nghiệp**, không phô trương, không dùng ngôn từ sales sáo rỗng.
   - Thể hiện rõ năng lực đa mảng thực tế: **Software & SaaS**, **Games & Real-time**, **AI Agents & Automation**, **UI/UX & Custom Tools** — không chỉ bó hẹp trong làm web.
   - Mặc định **tiếng Anh** (chuẩn săn việc quốc tế), có nút chuyển **EN / VI** gọn ở header.

2. **Định tuyến Multi-Persona (rất quan trọng để gắn cho Job Agent):**
   - `/` (Overview): Giới thiệu ngắn + năng lực cốt lõi + Selected Work (filter theo tag: `All`, `SaaS & Backend`, `Games & Real-Time`, `AI & Automation`, `UI/UX & Web`) + Trình độ/Kỹ năng + Timeline/Experience + Contact + nút tải CV.
   - Các route chuyên biệt (hoặc view lọc chia sẻ được qua URL):
     - `/work/dev` (hoặc `/?focus=dev`) — tập trung SaaS, Backend, System Architecture (`Solifyn`, `Bolac Server`).
     - `/work/games` (hoặc `/?focus=games`) — tập trung Game & Interactive (`Aether Crown`, `Bolac Online`, `TikTok Live Game`).
     - `/work/ai` (hoặc `/?focus=ai`) — tập trung AI Agents & Automation (`Job Hunter`, `36Flow Agent`).
     - `/work/design` (hoặc `/?focus=design`) — tập trung UI/UX, Editorial Web & Dashboards (`Vulcan UI`, `Solifyn Storefront`, `Live Control UI`).
   - Có trang/modal Case Study chi tiết cho từng dự án: Problem -> Architecture/Approach -> Tech Stack -> Measurable Outcome / Real Repo & Demo Links.

3. **Các mục bắt buộc phải có:**
   - Hero rõ ràng: Tên, định vị 1 câu, múi giờ (`GMT+7 • EU/US overlap`), trạng thái nhận việc (`Open to Remote Roles & Selected Projects`), CTA tới Work & Contact.
   - Skills & Tech Matrix chia theo nhóm rõ ràng (Languages, Frameworks, Infra/DB, Game/Graphics, AI/Automation, Design Tools).
   - Experience / Education / Languages (lấy từ `MASTER_TRUTH.md`; chỗ nào có `// FILL:` thì để marker rõ ràng trong file data trung tâm `src/data/portfolio.ts` để chủ repo điền sau, tuyệt đối không tự bịa bằng cấp hay tên công ty giả).
   - Contact Section: Email copy 1-click, Telegram/LinkedIn/GitHub links, và form liên hệ có API route Next.js (`/api/contact`) gửi được webhook Telegram hoặc email (đọc từ `.env`, không làm form giả chỉ `setState`).

4. **Kiểm chứng trước khi bàn giao:**
   - Chạy `npm run lint` và `npm run build` thành công không lỗi TypeScript/ESLint.
   - Chạy dev server, mở kiểm tra responsive (Desktop + Mobile) bằng trình duyệt/Playwright nếu có, chụp ảnh kiểm tra không vỡ layout hay tràn chữ.
```
