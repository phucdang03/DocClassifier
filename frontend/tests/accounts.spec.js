import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("Khôi phục tài khoản qua admin và thu hồi phiên khi khóa", async ({
  page,
  browser,
}) => {
  const email = randomUUID() + "@example.org";
  const password = randomUUID();
  const member = await browser.newPage({
    baseURL: test.info().project.use.baseURL,
  });
  async function login(p, name, pw) {
    await p.goto("/");
    await p.getByLabel("Email", { exact: true }).fill(name);
    await p.getByPlaceholder("Tối thiểu 8 ký tự").fill(pw);
    await p.getByRole("button", { name: "Đăng nhập", exact: true }).click();
    await expect(p.locator("header select")).toBeVisible();
  }
  try {
    const response = await page.request.post("/api/auth/register", {
      data: { email, password },
    });
    expect(response.status()).toBe(201);
    await login(member, email, password);
    await expect(member.locator('a[href="#users"]')).toHaveCount(0);
    await login(page, "admin@example.org", "test-password");
    page.on("dialog", (d) => d.accept());
    await page.locator('a[href="#users"]').click();
    const row = page.locator(".account-line").filter({ hasText: email });
    await row.getByText("Khóa", { exact: true }).click();
    await expect(row.getByText("Mở khóa")).toBeVisible();
    await member.reload();
    await member.getByText("Quên mật khẩu?").click();
    await row.getByText("Mở khóa").click();
    await expect(row.getByText("Khóa", { exact: true })).toBeVisible();
    await member.locator("[name=email]").fill(email);
    await member.getByText("Gửi yêu cầu").click();
    await expect(member.locator("[name=code]")).toBeVisible();
    await page.reload();
    await row.getByText("Cấp mã khôi phục").click();
    const code = await page.locator("code").innerText();
    await member.locator("[name=code]").fill(code);
    const next = randomUUID();
    await member.locator("[name=password]").fill(next);
    await member.getByText("Lưu mật khẩu mới").click();
    await expect(member.getByLabel("Email", { exact: true })).toBeVisible();
    await login(member, email, next);
    await page.getByText("Nhật ký bảo mật", { exact: true }).click();
    await expect(
      page.getByText("Đặt lại mật khẩu", { exact: true }).first(),
    ).toBeVisible();
  } finally {
    await member.close();
  }
});
