import { test, expect } from "@playwright/test";

test("TC37 · Chọn nhóm, xem trước, chuyển và hoàn tác", async ({ page }) => {
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page.getByLabel("Email").fill("batch37@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  await click("Đăng ký");
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  const headers = {
    Authorization:
      "Bearer " + (await page.evaluate(() => sessionStorage.getItem("token"))),
  };
  const ids = [];
  for (const n of [1, 2]) {
    const resp = await page.request.post("/api/documents", {
      headers,
      multipart: {
        file: {
          name: "hoc-bong-" + n + ".txt",
          mimeType: "text/plain",
          buffer: Buffer.from(
            "Thông báo học bổng sinh viên mùa thu năm 2026 đợt " + n,
          ),
        },
      },
    });
    expect(resp.ok()).toBeTruthy();
    ids.push((await resp.json()).id);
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
  await click("Sắp xếp thông minh");
  await click("Chọn nhóm 1");
  await page.getByLabel("Thư mục đích").fill("Học bổng");
  await click("Xem trước chuyển thư mục");
  await click("Chọn tất cả");
  await click("Xác nhận 2 tệp");
  expect((await read()).map((d) => d.folder)).toEqual([null, null]);
  await click("Thực hiện kế hoạch");
  await expect(page.getByText("Thành công 2/2", { exact: true })).toBeVisible();
  expect((await read()).map((d) => d.folder)).toEqual(["Học bổng", "Học bổng"]);
  await page.reload();
  await click("Sắp xếp thông minh");
  await click("Lịch sử kế hoạch");
  await page.getByRole("button", { name: /2\/2 thành công/ }).click();
  await click("Hoàn tác chuyển thư mục");
  await expect(page.getByText("Đã trả về thư mục trước")).toHaveCount(2);
  expect((await read()).map((d) => d.folder)).toEqual([null, null]);

  const labels = await (
    await page.request.get("/api/labels?label_set_id=1", { headers })
  ).json();
  const id = labels.find((l) => l.name === "Giáo dục").id;
  const change = await page.request.put(
    "/api/documents/" + ids[0] + "/labels?label_set_id=1",
    { headers, data: { expected_revision: 0, label_ids: [id] } },
  );
  expect(change.ok()).toBeTruthy();
  await click("Phân tích lại");
  await click("Giáo dục · 1");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody tr")).toContainText("hoc-bong-1.txt");
});
