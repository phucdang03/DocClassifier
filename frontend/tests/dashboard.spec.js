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
  await click("Xác nhận và gửi duyệt");
  await expect(page.locator("main .badge.completed")).toBeVisible();
  const url = page.url().replace("/ai", "");
  await click("Đăng xuất");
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
  await expect(page.getByPlaceholder("Tìm theo tên tài liệu")).toBeVisible();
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
  await page.getByPlaceholder("Tìm theo tên tài liệu").fill("học sinh");
  await click("Tìm");
  await expect(page.getByText("Chưa có tài liệu phù hợp")).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(0);
});

test("Khôi phục tệp bị gián đoạn trước khi nhận việc", async ({ page }) => {
  await login(page, "user");
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await page.getByPlaceholder("Tìm theo tên tài liệu").fill("retry092");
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
