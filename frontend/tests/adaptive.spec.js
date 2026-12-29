import { test, expect } from "@playwright/test";

async function setup(page, info, prefix) {
  const button = (name) => page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page
    .getByLabel("Email")
    .fill(prefix + info.repeatEachIndex + "@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("demo-only-36");
  await button("Đăng ký").click();
  const choice = page
    .locator(".choices")
    .getByRole("checkbox", { name: "Giáo dục", exact: true });
  async function upload(year, text) {
    await button("Tải tài liệu").click();
    await page.locator("input[type=file]").setInputFiles({
      name: year + ".txt",
      mimeType: "text/plain",
      buffer: Buffer.from(
        text ??
          "Sinh viên đăng ký nhận học bổng mùa thu tại trường năm " + year,
      ),
    });
    await button("Tải lên").click();
    await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
      timeout: 15000,
    });
  }
  return { button, choice, upload };
}

test("TC36 · Sửa lựa chọn trước khi lưu và dùng lại lịch sử riêng", async ({
  page,
}, info) => {
  const { button, choice, upload } = await setup(page, info, "adaptive36-");
  async function save() {
    await button("Lưu nhãn").click();
    await expect(
      page.getByText("Đã lưu nhãn riêng", { exact: true }),
    ).toBeVisible();
  }
  await upload(2025);
  await choice.check();
  await save();
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await upload(2026);
  await page.getByText("Gợi ý kết hợp", { exact: true }).click();
  const history = page.getByLabel("Dùng lịch sử gắn nhãn của tôi");
  await expect(history).not.toBeChecked();
  await history.check();
  await button("Tìm nhãn phù hợp").click();
  await expect(
    page.getByText(/1 tài liệu tương tự bạn đã gắn nhãn/),
  ).toBeVisible();
  await expect(
    page.getByText("Nhiều loại căn cứ", { exact: true }),
  ).toBeVisible();
  await expect(choice).not.toBeChecked();
  await button("Chọn Giáo dục").click();
  await expect(choice).toBeChecked();
  await choice.uncheck();
  await expect(button("Lưu nhãn")).toBeDisabled();
  await button("Chọn Giáo dục").click();
  await save();
  await page.reload();
  await expect(choice).toBeChecked();
  await expect(history).not.toBeChecked();
});

test("TC41 · Hiện căn cứ trên bộ riêng khi không có mô hình", async ({
  page,
}, info) => {
  const { button, choice, upload } = await setup(page, info, "topic41-");
  await page.getByRole("link", { name: "Bộ nhãn", exact: true }).click();
  await button("Tạo bộ nhãn").click();
  await page.getByLabel("Tên", { exact: true }).fill("Chủ đề riêng");
  await button("Lưu").click();
  await button("Thêm nhãn").click();
  await page.getByLabel("Tên", { exact: true }).fill("Giáo dục");
  await button("Lưu").click();
  await expect(button("Ẩn nhãn")).toBeVisible();
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await upload(2028, "Giáo trình về thiên văn");
  await page.getByText("Gợi ý kết hợp", { exact: true }).click();
  await button("Tìm nhãn phù hợp").click();
  await expect(page.getByText(/Bằng chứng còn yếu/)).toBeVisible();
  await expect(button("Chọn Giáo dục")).toHaveCount(0);
  await expect(choice).not.toBeChecked();
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await upload(2027);
  await page.getByText("Gợi ý kết hợp", { exact: true }).click();
  await button("Tìm nhãn phù hợp").click();
  await expect(
    page.getByText(/Cụm từ theo chủ đề · “Sinh viên”/),
  ).toBeVisible();

  await expect(
    page.getByText("Một loại căn cứ đạt ngưỡng", { exact: true }),
  ).toBeVisible();
  await expect(choice).not.toBeChecked();
  await button("Chọn Giáo dục").click();
  await expect(choice).toBeChecked();
});
