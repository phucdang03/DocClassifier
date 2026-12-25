import { test, expect } from "@playwright/test";
test("TC22 Kiểm tra nguồn TXT, PDF và từ chối khi thiếu căn cứ", async ({
  page,
}, testInfo) => {
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page.getByLabel("Email").fill("answers22@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  await click("Đăng ký");
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  const pdf = await page.context().newPage();
  await pdf.setContent(
    "<p>Hop dong thue nha</p><p style='break-before:page'>Tien coc 300 USD.</p>",
  );
  const buffer = await pdf.pdf();
  await pdf.close();
  const headers = {
    Authorization:
      "Bearer " + (await page.evaluate(() => sessionStorage.getItem("token"))),
  };
  for (const file of [
    {
      name: "Hợp đồng thuê nhà.txt",
      mimeType: "text/plain",
      buffer: Buffer.from(
        "Hợp đồng thuê nhà. Tiền cọc là 5.000.000 đồng.\nThời hạn một năm.",
      ),
    },
    { name: "Phụ lục.pdf", mimeType: "application/pdf", buffer },
  ]) {
    const r = await page.request.post("/api/documents", {
      headers,
      multipart: { file },
    });
    expect(r.ok()).toBeTruthy();
    const id = (await r.json()).id;
    await expect
      .poll(
        async () =>
          (
            await (
              await page.request.get("/api/documents/" + id, { headers })
            ).json()
          ).status,
        { timeout: 15000 },
      )
      .toBe("extracted");
  }
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await click("Hỏi đáp");
  await click("Tiền cọc là bao nhiêu?");
  const panel = page.getByRole("region", { name: "Hỏi đáp có nguồn" });
  await expect(panel).toContainText("5.000.000 đồng");
  await expect(panel).toContainText("300 USD");
  await testInfo.attach("TC22", {
    body: await page.screenshot({ fullPage: true }),
    contentType: "image/png",
  });
  await panel.getByRole("button", { name: /Mở nguồn.*txt/ }).click();
  await expect(page.locator("dialog mark")).toHaveText(
    "Tiền cọc là 5.000.000 đồng.",
  );
  await click("Đóng");
  await panel.getByRole("button", { name: /Mở nguồn.*pdf/ }).click();
  await expect(page.getByText("Trang 2 / 2", { exact: true })).toBeVisible({
    timeout: 15000,
  });
  await click("Đóng");
  await panel.getByText("Nhờ AI chọn lại dẫn chứng").click();
  await click("Đồng ý gửi câu hỏi và trích đoạn");
  await expect(panel.getByRole("button", { name: /Mở nguồn/ })).toHaveCount(1);
  await click("Hợp đồng nào hết hạn tháng tới?");
  await expect(panel).toContainText("2 hợp đồng chưa rõ ngày");
  await page
    .getByLabel("Câu hỏi", { exact: true })
    .fill("Trận bóng hôm qua ai thắng?");
  await click("Tìm câu trả lời");
  await expect(panel).toContainText("Chưa đủ bằng chứng");
});
