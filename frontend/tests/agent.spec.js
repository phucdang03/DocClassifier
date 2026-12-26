import { test, expect } from "@playwright/test";
test("TC23–24 Xem trước, hủy, xác nhận và thực hiện", async ({
  page,
}, testInfo) => {
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page.getByLabel("Email").fill("agent23@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  await click("Đăng ký");
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  const headers = {
    Authorization:
      "Bearer " + (await page.evaluate(() => sessionStorage.getItem("token"))),
  };
  const resp = await page.request.post("/api/documents", {
    headers,
    multipart: {
      file: {
        name: "hop-dong.txt",
        mimeType: "text/plain",
        buffer: Buffer.from("Hợp đồng thuê nhà. Tiền cọc là 5.000.000 đồng."),
      },
    },
  });
  const id = (await resp.json()).id;
  const read = async () =>
    await (await page.request.get("/api/documents/" + id, { headers })).json();
  await expect
    .poll(async () => (await read()).status, { timeout: 15000 })
    .toBe("extracted");
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await click("Trợ lý");
  await page.getByLabel("Thư mục dự kiến").fill("Nhà ở");
  await click("Tìm và xem trước");
  const region = page.getByRole("region", { name: "Trợ lý lập kế hoạch" });
  await expect(region).toContainText("Thư mục Nhà ở");
  await expect(region).toContainText("5.000.000 đồng");
  await expect(region).toContainText("3 bước");
  expect((await read()).folder).toBeNull();
  if (process.env.DC_PLAN_SCREENSHOT)
    await region.screenshot({ path: process.env.DC_PLAN_SCREENSHOT });
  await testInfo.attach("TC23", {
    body: await region.screenshot(),
    contentType: "image/png",
  });
  await click("Tạo bản nháp");
  await click("Hủy kế hoạch");
  await expect(region).toContainText("Đã hủy");
  expect((await read()).folder).toBeNull();
  await click("Đóng kế hoạch");
  await click("Tạo bản nháp");
  const details = page.getByRole("region", { name: "Chi tiết kế hoạch" });
  await details.getByRole("checkbox").check();
  await click("Xác nhận 1 tệp");
  await expect(details).toContainText("Đã xác nhận");
  expect((await read()).folder).toBeNull();
  if (process.env.DC_CONFIRM_SCREENSHOT)
    await details.screenshot({ path: process.env.DC_CONFIRM_SCREENSHOT });
  await click("Thực hiện kế hoạch");
  await expect(details).toContainText("Thành công 1/1");
  expect((await read()).folder).toBe("Nhà ở");
  await click("Lịch sử kế hoạch");
  await expect(region).toContainText("1/1 thành công");
});
