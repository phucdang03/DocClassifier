import { test, expect } from "@playwright/test";
import path from "node:path";

for (const width of [360, 1280])
  test(
    "TC27.2–3 · Bàn phím và sửa theo lô · " + width,
    async ({ page }, info) => {
      await page.setViewportSize({ width, height: 800 });
      const btn = (name) => page.getByRole("button", { name, exact: true });
      async function shot(name, target) {
        const file = name + "-" + width + ".png";
        const options = process.env.DC_SCREEN_DIR
          ? { path: path.join(process.env.DC_SCREEN_DIR, file) }
          : {};
        await info.attach(file, {
          body: await target.screenshot(options),
          contentType: "image/png",
        });
      }
      const fits = async () =>
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth),
        ).toBeLessThanOrEqual(width);
      await page.goto("/");
      await page.getByText("Đăng ký", { exact: true }).click();
      await page.getByLabel("Email").fill("batch27-" + width + "@example.org");
      await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
      await btn("Đăng ký").click();
      await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
      const headers = {
        Authorization:
          "Bearer " +
          (await page.evaluate(() => sessionStorage.getItem("token"))),
      };
      const ids = [];
      for (const name of ["thanh-cong.txt", "thu-lai-27.txt", "bo-qua.txt"]) {
        const res = await page.request.post("/api/documents", {
          headers,
          multipart: {
            file: {
              name,
              mimeType: "text/plain",
              buffer: Buffer.from("Hợp đồng thuê nhà " + name),
            },
          },
        });
        expect(res.status()).toBe(201);
        ids.push((await res.json()).id);
      }
      async function read(id) {
        return (
          await page.request.get("/api/documents/" + id, { headers })
        ).json();
      }
      for (const id of ids)
        await expect
          .poll(async () => (await read(id)).status)
          .toBe("extracted");
      if (width === 360) {
        await expect(page.locator("nav")).toBeHidden();
        await btn("Menu").press("Enter");
        await expect(page.locator("nav a").first()).toBeFocused();
        await page.keyboard.press("Escape");
        await expect(btn("Menu")).toBeFocused();
        await page.keyboard.press("Enter");
      }
      await page
        .locator("nav")
        .getByText("Tài liệu", { exact: true })
        .press("Enter");
      const trigger = btn("Sắp xếp thanh-cong.txt");
      await trigger.press("Enter");
      const dialog = page.getByRole("dialog", { name: "Sắp xếp tài liệu" });
      await expect(dialog).toBeVisible();
      await expect(btn("Đóng")).toBeFocused();
      await page.keyboard.press("Tab");
      await expect(dialog.getByLabel("Tên hiển thị")).toBeFocused();
      await expect(btn("Lưu")).toBeInViewport();
      await fits();
      await shot("Hop-thoai", page);
      await page.keyboard.press("Escape");
      await expect(trigger).toBeFocused();
      await page.keyboard.press("Tab");
      await expect(trigger).not.toBeFocused();
      await btn("Trợ lý").press("Enter");
      await page.getByLabel("Thư mục dự kiến").fill("Nhà ở");
      await btn("Tìm và xem trước").press("Enter");
      await btn("Tạo bản nháp").press("Enter");
      const plan = page.getByRole("region", { name: "Chi tiết kế hoạch" });
      await expect(plan.getByRole("checkbox")).toHaveCount(3);
      await btn("Chọn tất cả").press("Enter");
      await plan.getByRole("checkbox", { name: /bo-qua/ }).press("Space");
      await expect(plan).toContainText("Đã chọn 2/3");
      const confirm = btn("Xác nhận 2 tệp");
      await confirm.focus();
      await expect(confirm).toBeInViewport();
      await fits();
      await shot("Chon-tep", plan);
      const approval = page.waitForRequest((r) => r.url().endsWith("/confirm"));
      await confirm.press("Enter");
      expect((await approval).postDataJSON().document_ids.sort()).toEqual(
        ids.slice(0, 2).sort(),
      );
      await expect(plan).not.toContainText("bo-qua.txt");
      await btn("Thực hiện kế hoạch").press("Enter");
      await expect(plan).toContainText("Thành công 1/2");
      await expect(plan).toContainText("Lỗi ghi dữ liệu");
      await expect(plan).not.toContainText("Tệp #" + ids[2]);
      await expect(plan).toContainText("thu-lai-27.txt");
      await expect(plan.getByRole("button", { name: /Thử lại/ })).toHaveCount(
        1,
      );
      const folders = () =>
        Promise.all(ids.map(async (id) => (await read(id)).folder));
      expect(await folders()).toEqual(["Nhà ở", null, null]);
      await fits();
      await shot("Ket-qua", plan);
      const retry = page.waitForRequest((r) =>
        r.url().endsWith("/retry/" + ids[1]),
      );
      await btn("Thử lại tệp #" + ids[1]).press("Enter");
      expect((await retry).method()).toBe("POST");
      await expect(plan).toContainText("Thành công 2/2");
      expect(await folders()).toEqual(["Nhà ở", "Nhà ở", null]);
      await expect(plan.getByRole("button", { name: /Thử lại/ })).toHaveCount(
        0,
      );
      await fits();
    },
  );
