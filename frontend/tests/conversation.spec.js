import { test, expect } from "@playwright/test";

test("TC38 · Hội thoại nhiều tệp và xác nhận đề xuất", async ({ page }) => {
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page.getByLabel("Email").fill("dialogue38@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  await click("Đăng ký");
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  const headers = {
    Authorization:
      "Bearer " + (await page.evaluate(() => sessionStorage.getItem("token"))),
  };
  const ids = [];
  for (const n of [5, 7]) {
    const response = await page.request.post("/api/documents", {
      headers,
      multipart: {
        file: {
          name: "hoc-phi-" + n + ".txt",
          mimeType: "text/plain",
          buffer: Buffer.from(
            "Giáo dục đại học. Học phí là " + n + " triệu đồng.",
          ),
        },
      },
    });
    expect(response.ok()).toBeTruthy();
    ids.push((await response.json()).id);
  }
  const read = () =>
    Promise.all(
      ids.map(async (id) =>
        (await page.request.get("/api/documents/" + id, { headers })).json(),
      ),
    );
  await expect
    .poll(async () => (await read()).every((d) => d.status === "extracted"), {
      timeout: 15000,
    })
    .toBe(true);
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await click("Trợ lý");
  await click("Hội thoại tài liệu");
  async function send(text) {
    await page.getByLabel("Tin nhắn trợ lý").fill(text);
    await click("Gửi");
  }
  const reply = page.locator(
    'section[aria-label="Hội thoại tài liệu"] [aria-live=polite]',
  );
  await send("Tìm học phí");
  await expect(reply).toContainText("Kết quả tìm kiếm");
  await click("So sánh");
  await expect(reply).toContainText("Chung cho cả nhóm");
  await expect(reply).toContainText("5 triệu");
  await expect(reply).toContainText("7 triệu");
  await send("Học phí là bao nhiêu?");
  await expect(reply).toContainText("Dẫn chứng cho câu hỏi");
  await reply
    .getByRole("button", { name: /Xem nguồn/ })
    .first()
    .click();
  await expect(page.locator("dialog mark")).toContainText("Học phí");
  await click("Đóng");
  const external = page.getByText("Xem trước khi nhờ AI tổng hợp", {
    exact: true,
  });
  await external.click();
  await expect(page.getByText(/Chi phí dự trù/)).toBeVisible();
  await expect(page.getByText(/Tệp 1 · “Học phí/)).toBeVisible();
  await click("Đồng ý gửi và tổng hợp");
  const digest = page.getByRole("region", { name: "Tổng hợp từ nguồn" });
  await expect(digest).toContainText("5 triệu");
  await expect(digest).toContainText("7 triệu");
  await expect(external).toHaveCount(0);
  await click("Phân loại");
  await click("Gán nhãn Giáo dục · 2 tệp");
  await click("Xem trước đề xuất");
  await click("Chọn tất cả");
  await click("Xác nhận 2 tệp");
  expect((await read()).every((d) => !d.labels.length)).toBeTruthy();
  await click("Thực hiện kế hoạch");
  await expect(page.getByText("Thành công 2/2", { exact: true })).toBeVisible();
  expect(
    (await read()).every((d) => d.labels[0].name === "Giáo dục"),
  ).toBeTruthy();
  await click("Quay lại hội thoại");
  await click("Gợi ý quy tắc");
  await expect(
    page.getByRole("button", {
      name: "Nhãn Giáo dục → thư mục Giáo dục · 2 tệp",
    }),
  ).toBeVisible();
  await click("Xóa hội thoại");
  await expect(reply).toBeEmpty();
});
