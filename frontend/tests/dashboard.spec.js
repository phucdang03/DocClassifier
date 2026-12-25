import { readFile } from "node:fs/promises";
import { test, expect } from "@playwright/test";
async function login(page, role) {
  page.on("pageerror", (e) => console.log(e.message));
  await page.goto("/");
  await page.getByLabel("Email").fill(role + "@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
}
test("Dự đoán, gửi phản hồi, duyệt độc lập và huấn luyện lại", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const nav = (name) =>
    page.locator("nav").getByText(name, { exact: true }).click();
  page.on("dialog", (d) => d.accept());
  await page.goto("/");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").waitFor();
  await page.screenshot({ path: "test-results/login.png" });
  await login(page, "user");
  await expect(page.locator("nav")).not.toContainText("Mô hình");
  await click("Tải tài liệu");
  await page.locator("input[type=file]").setInputFiles({
    name: "phan-tich.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("đầu tư thị trường kinh tế doanh nghiệp"),
  });
  await click("Tải lên");
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
    timeout: 12000,
  });
  await click("Dự đoán AI");
  await click("Dự đoán và lưu");
  await click("Lưu nhãn vào kho riêng");
  await expect(page.getByText("Nhãn cá nhân", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.locator(".choices input:checked").first()).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Rút quyền huấn luyện" }),
  ).toHaveCount(0);
  await click("Chia sẻ để huấn luyện");
  await expect(page.getByRole("dialog")).toContainText("toàn bộ văn bản");
  await click("Đồng ý và gửi duyệt");
  await expect(page.locator("main .badge.completed")).toBeVisible();
  const url = page.url().replace("/ai", "");
  await click("Đăng xuất");
  await expect(page.getByLabel("Email")).toBeVisible();
  await login(page, "admin");
  await page.goto(url);
  await expect(page.getByText(/Không tìm thấy tài liệu/)).toBeVisible();
  await nav("Gán nhãn & duyệt");
  await expect(page.getByText("phan-tich.txt")).toHaveCount(0);
  const review = page.getByRole("button", { name: "Xem để duyệt" }).last();
  await review.click();
  await expect(page.locator("dialog article")).toHaveText(
    "đầu tư thị trường kinh tế doanh nghiệp",
  );
  await expect(page.locator("dialog")).not.toContainText("phan-tich.txt");
  await click("Phê duyệt");
  await expect(page.getByText("Đã phê duyệt", { exact: true })).toBeVisible();
  await nav("Bộ nhãn");
  await click("Thêm nhãn");
  await page.getByLabel("Tên", { exact: true }).fill("Công nghệ");
  await click("Lưu");
  await expect(page.getByText("Công nghệ")).toBeVisible();
  await nav("Tập dữ liệu");
  await expect(page.getByText("2 mẫu · 0 mẫu rỗng")).toBeVisible();
  await nav("Mô hình");
  await click("Kiểm tra sẵn sàng");
  await expect(page.getByText("Mô hình sẵn sàng")).toBeVisible();
  await click("Huấn luyện lại");
  await click("Bắt đầu huấn luyện");
  await expect(page.getByText("Phiên bản 2 · #2")).toBeVisible();
  await click("Kích hoạt");
  await page.getByLabel("Lý do").fill("Triển khai thử");
  await page.locator("dialog button.primary").click();
  await expect(page.getByText("Đang sử dụng mô hình #2")).toBeVisible();
  await nav("Phân loại AI");
  await page.locator("textarea").fill("thị trường kinh tế");
  await click("Phân loại");
  await expect(page.getByText(/Mô hình #2 · Phiên bản/)).toBeVisible();
  await nav("Tổng quan");
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 1220 });
  await page.mouse.move(0, 0);
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator("nav a.active")).toHaveText("Tổng quan");
  await page.screenshot({ path: "test-results/dashboard.png", fullPage: true });
  expect(errors).toEqual([]);
});
test("Đăng ký và điều hướng trên điện thoại", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  page.on("pageerror", (e) => console.log(e.message));
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page.getByLabel("Email").fill("mobile@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  await page.getByRole("button", { name: "Đăng ký" }).click();
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
  await page.getByRole("button", { name: "Menu" }).click();
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await expect(
    page.getByPlaceholder("Tìm theo tên hoặc nội dung"),
  ).toBeVisible();
});

test("Tạo, khóa và huấn luyện từ tập dữ liệu mới", async ({ page }) => {
  await login(page, "admin");
  page.on("dialog", (dialog) => dialog.accept());
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.locator("nav").getByText("Tập dữ liệu").click();
  await click("Tạo tập dữ liệu");
  await page.getByLabel("Tên tập dữ liệu").fill("Phiên thử nghiệm");
  await click("Lưu");
  await expect(
    page.getByRole("heading", { name: "Phiên thử nghiệm" }),
  ).toBeVisible();
  await click("Tạo phiên bản");
  await page.getByLabel("Validation (%)").fill("0");
  await page.getByLabel("Test (%)").fill("0");
  await click("Tạo bản nháp");
  await click("Khóa phiên bản");
  await click("Huấn luyện");
  await click("Bắt đầu huấn luyện");
  await expect(page.getByText("Kiểm tra tệp")).toBeVisible();
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await page.getByPlaceholder("Tìm theo tên hoặc nội dung").fill("học sinh");
  await click("Tìm");
  await expect(page.getByText("Chưa có tài liệu phù hợp")).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(0);
});

test("Khôi phục tệp bị gián đoạn trước khi nhận việc", async ({ page }) => {
  await login(page, "user");
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await page.getByPlaceholder("Tìm theo tên hoặc nội dung").fill("retry092");
  await page.getByRole("button", { name: "Tìm", exact: true }).click();
  await page
    .locator("tbody a.filename")
    .filter({ hasText: "retry092.txt" })
    .click();
  await page.getByRole("button", { name: "Trích xuất lại" }).click();
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
    timeout: 12000,
  });
});

test("Sửa nhãn riêng và rút quyền của mẫu đã được duyệt", async ({ page }) => {
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await login(page, "user");
  // The first seeded document belongs to this user and was used in dataset 1.
  await page.goto("/#doc/1");
  const personal = page
    .locator(".choices")
    .getByRole("checkbox", { name: "Giáo dục" });
  await expect(personal).not.toBeChecked();
  await personal.check();
  await click("Lưu nhãn");
  await expect(
    page.getByText("Đã lưu nhãn riêng", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(personal).toBeChecked();
  const grants = page.getByRole("region", { name: "Đóng góp huấn luyện" });
  await expect(grants).toContainText("Kinh tế");
  await expect(grants).not.toContainText("Giáo dục");
  await click("Rút quyền huấn luyện");
  await click("Xác nhận rút quyền");
  await expect(
    page.getByText("Đã rút quyền huấn luyện", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(personal).toBeChecked();
  await expect(grants).toContainText("Chia sẻ để huấn luyện");
  await click("Lịch sử");
  await expect(page.getByText(/· Đã rút quyền/)).toBeVisible();
  await click("Đăng xuất");
  await expect(page.getByLabel("Email")).toBeVisible();
  await login(page, "admin");
  await page.locator("nav").getByText("Tập dữ liệu").click();
  await expect(page.getByText(/Chủ kho đã rút quyền sử dụng/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Huấn luyện", exact: true }),
  ).toHaveCount(0);
});
test("R13.1–2 Người dùng quản lý bộ cá nhân", async ({ page }) => {
  await login(page, "user");
  await page.getByRole("link", { name: "Bộ nhãn", exact: true }).click();
  const button = (name) => page.getByRole("button", { name, exact: true });
  await expect(button("Thêm nhãn")).toHaveCount(0);
  await button("Tạo bộ nhãn").click();
  await page.getByLabel("Tên", { exact: true }).fill("Công việc");
  await button("Lưu").click();
  await expect(
    page.locator('select[aria-label="Bộ nhãn hiện tại"] option:checked'),
  ).toHaveText("Công việc · Cá nhân");
  await button("Thêm nhãn").click();
  await page.getByLabel("Tên", { exact: true }).fill("Hợp đồng");
  await button("Lưu").click();
  await expect(page.getByText("Hợp đồng", { exact: true })).toBeVisible();
  await button("Ẩn nhãn").click();
  await button("Khôi phục").click();
  await expect(button("Ẩn nhãn")).toBeVisible();
});

test("TC14 Khám phá, bỏ qua và chỉ lưu cụm từ đã sửa", async ({ page }) => {
  await login(page, "user");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Tải tài liệu");
  await page.locator("input[type=file]").setInputFiles({
    name: "thue-nha.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "HỢP ĐỒNG THUÊ NHÀ\nThời hạn thuê là một năm. Tiền đặt cọc được thanh toán.",
    ),
  });
  await click("Tải lên");
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
    timeout: 15000,
  });
  await click("Khám phá");
  await click("Bỏ qua tất cả");
  await click("Khám phá");
  await page
    .getByRole("checkbox", { name: "HỢP ĐỒNG THUÊ NHÀ", exact: true })
    .check();
  await page.getByLabel("Tên nhãn 1", { exact: true }).fill("Thuê căn hộ");
  await page.getByLabel("Tên bộ cá nhân mới").fill("Bất động sản");
  await click("Tạo bộ và lưu nhãn (1)");
  await expect(page.locator(".choices input:checked")).toHaveCount(1);
  await expect(page.locator(".choices")).toContainText("Thuê căn hộ");
  await expect(page.locator(".choices input")).toHaveCount(1);
});

test("TC15 Tìm không dấu, đổi tên, chuyển thư mục và mở lại", async ({
  page,
}) => {
  await login(page, "user");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  const library = () =>
    page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await click("Tải tài liệu");
  await page.locator("input[type=file]").setInputFiles({
    name: "A15.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Hợp đồng thuê nhà số 1515"),
  });
  await click("Tải lên");
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
    timeout: 15000,
  });
  await library();
  await page.getByRole("searchbox").fill("hoc sinh");
  await click("Tìm");
  await page.getByText("Lọc theo nhãn", { exact: true }).click();
  await page.getByRole("checkbox", { name: "Giáo dục", exact: true }).check();
  await page.getByRole("checkbox", { name: "Kinh tế", exact: true }).check();
  await expect(page.locator("tbody")).toContainText("Giáo dục học sinh");
  await page.getByLabel("Cách khớp nhãn").selectOption("all");
  await expect(page.getByText("Chưa có tài liệu phù hợp")).toBeVisible();
  await click("Xóa bộ lọc");
  await page.getByRole("searchbox").fill("hop dong thue nha so 1515");
  await click("Tìm");
  await expect(page.locator(".excerpt")).toContainText("Hợp đồng thuê nhà");
  await click("Sắp xếp A15.txt");
  await page.getByLabel("Tên hiển thị").fill("Căn hộ 1515.txt");
  await page.getByLabel("Thư mục cá nhân").fill("Nhà thuê");
  await page.getByLabel("Đánh dấu yêu thích").check();
  await click("Lưu");
  await expect(page.locator("tbody")).toContainText("Căn hộ 1515.txt");
  await click("Đăng xuất");
  await expect(page.getByLabel("Email")).toBeVisible();
  await login(page, "user");
  await library();
  await page.getByLabel("Chỉ yêu thích").check();
  await page.getByLabel("Lọc thư mục").selectOption({ label: "Nhà thuê" });
  await page.getByRole("searchbox").fill("can ho 1515");
  await click("Tìm");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody")).toContainText("Căn hộ 1515.txt");
});

test("TC16 PDF gốc, thùng rác, khôi phục và xóa có xác nhận", async ({
  page,
}) => {
  const source = await page.context().newPage();
  await source.setContent(
    "<p>Document lifecycle 16</p><p style='break-before:page'>Second page</p>",
  );
  const buffer = await source.pdf();
  await source.close();
  await login(page, "user");
  page.on("dialog", (dialog) => dialog.accept());
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Tải tài liệu");
  await page
    .locator("input[type=file]")
    .setInputFiles({ name: "TC16.pdf", mimeType: "application/pdf", buffer });
  await click("Tải lên");
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
    timeout: 15000,
  });
  await click("Đọc PDF");
  await expect(page.getByText("Trang 1 / 2", { exact: true })).toBeVisible({
    timeout: 15000,
  });
  await click("Trang sau");
  await expect(page.getByText("Trang 2 / 2", { exact: true })).toBeVisible();
  await click("Đóng");
  const result = page.waitForEvent("download");
  await click("Tải bản gốc");
  expect((await readFile(await (await result).path())).equals(buffer)).toBe(
    true,
  );
  async function trash() {
    await click("Chuyển vào thùng rác");
    await page.getByRole("link", { name: "Thùng rác" }).click();
    await expect(
      page.locator(".trash-item").filter({ hasText: "TC16.pdf" }),
    ).toBeVisible();
  }
  await trash();
  await click("Khôi phục");
  await expect(page.getByRole("heading", { name: "TC16.pdf" })).toBeVisible();
  await trash();
  await click("Xóa hẳn");
  await expect(page.getByRole("dialog")).toContainText("Bản sao lưu");
  await click("Xác nhận xóa khỏi kho trực tuyến");
  await expect(page.getByText("Thùng rác trống")).toBeVisible();
});

test("TC17.2 Nhập theo lô, hủy và thử lại riêng", async ({ page }) => {
  await login(page, "user");
  await page.getByRole("button", { name: "Tải tài liệu" }).click();
  const txt = (name, text) => ({
    name,
    mimeType: "text/plain",
    buffer: Buffer.from(text),
  });
  await page
    .locator("input[type=file]")
    .setInputFiles([
      txt("a17.txt", "Batch 17"),
      txt("b17.txt", "Batch 17"),
      txt("fail17.pdf", "invalid"),
      txt("stop17.txt", "Cancel 17"),
    ]);
  const modal = page.getByRole("dialog");
  await modal.getByRole("button", { name: "Hủy stop17.txt" }).click();
  await modal.getByRole("button", { name: "Tải lên" }).click();
  for (const status of ["Hoàn tất", "Trùng", "Lỗi", "Đã hủy"])
    await expect(modal.getByText(status, { exact: true })).toBeVisible({
      timeout: 15000,
    });
  const row = modal.locator(".line").filter({ hasText: "stop17.txt" });
  await row.getByRole("button", { name: "Thử lại" }).click();
  await expect(row.getByText("Hoàn tất")).toBeVisible({ timeout: 15000 });
});

test("TC19 Lưu cụm từ vào bộ có sẵn và giữ tên khi xung đột", async ({
  page,
}) => {
  await login(page, "user");
  const id = await page.evaluate(async () => {
    const response = await fetch("/api/label-sets", {
      method: "POST",
      headers: {
        Authorization: "Bearer " + sessionStorage.getItem("token"),
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ name: "Hồ sơ thuê nhà 19" }),
    });
    return (await response.json()).id;
  });
  await page.reload();
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Tải tài liệu");
  await page.locator("input[type=file]").setInputFiles({
    name: "tc19.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc\nHỢP ĐỒNG THUÊ NHÀ\nĐịa chỉ căn hộ số 19",
    ),
  });
  await click("Tải lên");
  await click("Khám phá");
  await page
    .getByRole("checkbox", { name: "HỢP ĐỒNG THUÊ NHÀ", exact: true })
    .check();
  const name = page.getByLabel("Tên nhãn 1", { exact: true });
  await name.fill("Thuê căn hộ 19");
  await page.getByLabel("Lưu vào bộ cá nhân").selectOption(String(id));
  await page.route(
    "**/discovery/1",
    (route) =>
      route.fulfill({
        status: 409,
        json: { detail: "Văn bản đã thay đổi. Hãy kiểm tra lại." },
      }),
    { times: 1 },
  );
  await click("Lưu gợi ý đã chọn (1)");
  await expect(page.getByRole("alert")).toContainText("Văn bản đã thay đổi");
  await expect(name).toHaveValue("Thuê căn hộ 19");
  await click("Lưu gợi ý đã chọn (1)");
  await expect(page.locator(".choices input:checked")).toHaveCount(1);
  await expect(page.locator(".choices")).toContainText("Thuê căn hộ 19");
  await page.goto("/#home");
  await expect(page.locator(".ring")).toContainText(/1\/\d+ có nhãn/);
});

test("TC19.1 Vòng tiến độ độc lập với duyệt huấn luyện", async ({
  page,
}, testInfo) => {
  let labeled = 3,
    total = 3;
  await page.route("**/annotations/stats?*", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({
      response,
      json: {
        ...data,
        labeled,
        total,
        approved: 0,
        completed: 0,
        rejected: 0,
        in_progress: labeled,
        pending: total - labeled,
      },
    });
  });
  await login(page, "user");
  const ring = page.locator(".ring");
  await expect(ring).toContainText("100%");
  await expect(ring).toContainText("3/3 có nhãn");
  await testInfo.attach("TC19.1", {
    body: await page.locator(".progress").screenshot(),
    contentType: "image/png",
  });
  for (const [count, size, label] of [
    [2, 3, "2/3 có nhãn"],
    [2, 2, "2/2 có nhãn"],
    [0, 2, "0/2 có nhãn"],
    [0, 0, "Chưa có tài liệu"],
  ]) {
    labeled = count;
    total = size;
    await page.reload();
    await expect(ring).toContainText(label);
  }
});

test("TC20 Xem trước, từ chối, xác nhận và chỉ lưu trường đã chọn", async ({
  page,
}) => {
  await login(page, "user");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Tải tài liệu");
  await page.locator("input[type=file]").setInputFiles({
    name: "tc20.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "🏠 Hồ sơ riêng\nHợp đồng thuê căn hộ\nThông tin cá nhân",
    ),
  });
  await click("Tải lên");
  await click("Phân tích");
  let sent = 0;
  page.on("request", (req) => {
    if (req.method() === "POST" && req.url().endsWith("/analysis")) sent++;
  });
  const preview = async () => {
    const area = page.getByLabel("Bôi đen đoạn cần phân tích");
    await area.focus();
    await area.evaluate((el) =>
      el.setSelectionRange(
        el.value.indexOf("Hợp đồng"),
        el.value.lastIndexOf("\n"),
      ),
    );
    await click("Xem trước chi phí");
    await expect(page.locator(".analysis-excerpt")).toHaveText(
      "Hợp đồng thuê căn hộ",
    );
    await expect(page.getByText(/OpenAI ·/)).toBeVisible();
    await expect(page.getByText(/USD/)).toBeVisible();
  };
  await preview();
  await click("Hủy");
  expect(sent).toBe(0);
  await preview();
  await click("Đồng ý gửi đoạn này");
  const save = page.getByRole("button", { name: "Lưu trường đã chọn" });
  await expect(save).toBeDisabled();
  expect(sent).toBe(1);
  await page.getByRole("checkbox", { name: "Loại văn bản" }).check();
  await save.click();
  await expect(page.getByText("Bản phân tích đã lưu")).toBeVisible();
  await page.reload();
  await click("Phân tích");
  await expect(page.getByText("Bản phân tích đã lưu")).toBeVisible();
  await expect(
    page.getByRole("region", { name: "Phân tích tài liệu" }),
  ).not.toContainText("Ngày hết hạn");
  await click("Gán nhãn cục bộ");
  await expect(page.getByRole("button", { name: "Khám phá" })).toBeVisible();
});

test("TC21 Tìm theo nghĩa, kết hợp từ khóa và mở tài liệu", async ({
  page,
}) => {
  await login(page, "user");
  const doc = await page.locator(".filename").first().getAttribute("href");
  const id = Number(doc.split("/").pop());
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await page.route("**/api/semantic?*", (route) =>
    route.fulfill({ json: { enabled: true, total: 1, ready: 1 } }),
  );
  await page.route("**/api/semantic", (route) => {
    const { query, mode } = route.request().postDataJSON();
    expect(query).toBe("chỗ ở");
    return route.fulfill({
      json:
        mode === "e5"
          ? []
          : [
              {
                document_id: id,
                filename: "Nhà thuê.pdf",
                excerpt: "Hợp đồng thuê căn hộ",
                page: 2,
                position: 1,
                start: 30,
                end: 49,
              },
            ],
    });
  });
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Tìm theo nghĩa");
  await page.getByLabel("Câu tìm kiếm").fill("chỗ ở");
  await click("Tìm đoạn liên quan");
  await expect(page.getByText(/Chưa có đoạn đủ liên quan/)).toBeVisible();
  await page.getByLabel("Phương pháp tìm").selectOption("hybrid");
  await click("Tìm đoạn liên quan");
  await expect(page.getByText(/Trang 2 · Đoạn 2/)).toBeVisible();
  await page.getByRole("link", { name: "Nhà thuê.pdf" }).click();
  await expect(page).toHaveURL(new RegExp("#doc/" + id + "$"));
});
