# Nhật ký bàn giao

## Sprint 44 · feat/sprint-44 từ f33f9ce

Chốt challenge44 ở 79206f1, sửa adaptive và evaluate42, thêm evaluate44 cùng test_sprint44 ở ee80c8a. Tách blind44 sau khi chốt quy tắc ở b4250c1. Ruff đạt, 46 ca liên quan đạt. Sửa ca kiểm thử hạn mức hội thoại dùng lẫn thời hạn hai báo giá. [Lệnh đo và kết quả E5 cục bộ](../sprint44.md). Kiểm tra CI trước khi hợp nhất, chưa UAT.

## Sprint 43

feat/sprint-43 từ 20eb818, multi43 ở 97c8d22. Sửa adaptive và evaluate42, bổ sung evaluate43 và test_sprint43. Ruff đạt, pytest 314 đạt / 6 bỏ qua (liên kết Windows, OCR và boto3). [Đối chứng](../sprint43.md) dùng E5 cục bộ. Xác minh CI trên PR và main. UAT nghiệp vụ còn mở.

## Sprint 42

feat/sprint-42 từ d53edcb, danh mục 77c49ab, thuật toán 1e6eb64. Sửa adaptive, conversation, giao diện và thêm evaluate42. Ruff đạt, pytest 310 đạt / 6 bỏ qua (liên kết Windows, OCR và boto3), unittest scripts 42 đạt / 1 bỏ qua, tsc và Vite đạt, Playwright 24 đạt / 1 bỏ qua (E5 với pgvector). Xem [phép đo ngoại tuyến](../sprint42.md). Kiểm tra CI trên PR và main, giữ mở UAT và chưa phát hành.

## Sprint 41

feat/sprint-41 từ e3ab9f8. Chốt danh mục f2ceb9d và bộ xếp hạng 508b67a. Chạy evaluate41 với E5, pytest 298 đạt và 6 bỏ qua, Playwright 24 đạt và 1 bỏ qua. Bổ sung fetch_wiki41, cập nhật review40 và kiểm tra dữ liệu sai. Chưa dùng hồ sơ nghiệp vụ.

## Sprint 40

feat/sprint-40 từ 0488997. Thêm tests/test_sprint40.py, sửa services/answers.py và bổ sung scripts/review40.py vào CI. Pytest SQLite đạt 295, bỏ qua 6. Playwright đạt 23, bỏ qua 1. Unittest scripts đạt 42, bỏ qua 1. Đã chạy lại TC40 sau khi bổ sung vi94. Chưa có UAT, E5 thật hoặc nghiệm thu máy đích trong lần này.

## Sprint 39 · feat/sprint-39 từ 5ec0100

R39.1–4 · services/conversation.py, synthesis.py, routes agent và answers, giao diện Synthesis, tests/test_rag39.py. Ruff, pytest 36 ca liên quan, Prettier, typecheck, build và Chromium 5 ca đạt. [Đánh giá với E5 thật và LLM giả lập](../sprint39.md). Chưa gọi API trả phí hoặc nghiệm thu trên hồ sơ nghiệp vụ.

## Sprint 38 · feat/sprint-38 từ 9e14f17

R38.1–4 · services/conversation.py, routes agent và plans, React Conversation, Plans và TC38. Ruff, pytest 32 ca liên quan, Prettier, npm run typecheck, build và Playwright Chromium 5 ca đạt. [Thử nghiệm và giới hạn](../sprint38.md). Cần đối chiếu CI và thử hồ sơ nghiệp vụ độc lập.

## Sprint 37 · feat/sprint-37 từ c8a709d

R37.1–4 · services/organization.py, plans, API documents, giao diện Organization và PlanDetail. Ruff, pytest 27 ca, Prettier, npm run typecheck, build và Playwright Chromium 3 ca đạt. PR #31 vào feat/sprint-35 sau khi #30 đã vào main 3797537 nên PR lần này bao gồm cả S36. [Giới hạn và nghiệm thu](../sprint37.md).

## Sprint 36 · feat/sprint-36 từ 32c2bc4

R36.1–4 · API discovery, services/adaptive.py, giao diện Adaptive và benchmark_adaptive. Ruff đạt, pytest 55 ca liên quan và 1 ca lọc trùng một phần đạt. npm ci, npm run build và hai ca Playwright adaptive, demo28 trên Chromium đạt. Đã chạy [đánh giá E5](../sprint36.md). Cần kiểm tra CI, nghiệm thu độc lập và PR #30 trước khi hợp nhất.

## Sprint 35 · feat/sprint-35 từ d5d1534

R35.1–4 · scripts/quality35.py, scripts/fixtures/wiki35.json, marketplace và kiểm thử. 41 kiểm thử scripts Linux đạt. E5 thật trên Linux, Codex và Claude Code nhận diện skill. [Kết quả và hạn chế](../sprint35.md).

## Sprint 34 · feat/sprint-34 từ 68330f8

R34.1–4 · scripts/quality34.py, scripts/check_readers34.py, marketplace, workflow Windows. 38 kiểm thử scripts đạt trên Linux. [Kết quả, hạn chế và cách chạy lại](../sprint34.md). Chưa thử mua hoặc hội thoại mô hình thật.

## Sprint 33 · feat/sprint-33 từ 2d8b047

R33.1–4 · marketplace/doc-classifier, scripts/package_skill.py, test_marketplace.py. 35 kiểm thử scripts đạt. Codex nhận diện skill, hai tệp mẫu TXT đạt, kiểm tra PDF và DOCX trong thư mục tạm. Xem [giới hạn và bước tiếp theo](../sprint33.md).

## Sprint 32 · feat/sprint-32 từ ede823e

R32.1–3 · skills/doc-classifier, scripts/package_skill.py và test_package_skill.py. 31 kiểm thử scripts đạt, Ruff đạt. [Bằng chứng và giới hạn](../sprint32.md). Tiếp theo thử bằng client thực và đối chiếu điều khoản Agensi.

## Sprint 31 · feat/sprint-31 từ 3f8c45d

R31.1–3 · app/scripts/local_model.py, local_preview.py và tests/test_local_model.py. Ruff đạt. 79 ca Linux đạt trong các nhóm S30 và test_local_model. Đã thử từ chối nhãn sai cho demo28.txt. [Cách chạy và giới hạn](../sprint31.md). Chưa thử Windows hay Agensi. Tiếp theo thử đóng gói skill.

## Sprint 30 · feat/sprint-30 từ 638d5ec

R30.1–3 · app/scripts/local_preview.py, services/extraction.py và tests/test_local_preview.py. [Hướng dẫn](../sprint30.md). Ruff đạt. 67 ca trong local_preview, extraction, ocr_quality, classifier_core, agent, plans, predictions, training và discovery đạt sau khi cấu hình TESSDATA_PREFIX cho vie và Poppler hệ thống. Demo Học bổng đạt. Chưa thử Windows, PostgreSQL, trình duyệt hoặc Agensi. Tiếp theo duyệt từng tệp.

## Sprint 29 · feat/sprint-29 từ a7363c3

Tách app/docclassifier_core, nối lại training, benchmark_vi, predictions và routes/agent. Ruff check . đạt trong backend. 34 kiểm thử SQLite và lõi đạt theo [lệnh và demo](../sprint29.md). Đã chạy demo. Chưa chạy PostgreSQL, UI hay Agensi trong phiên này. Tiếp theo thử CLI chỉ đọc.

## Sprint 28 · feat/sprint-28 từ 4943d5e

R28.1–3 xem docs/sprint28.md. python -m unittest discover -s scripts đạt 30 ca. Playwright demo28.spec.js lặp hai lượt đạt trên Chrome. pilot_baseline đạt 11/40 Hit@3 với 25 câu trống. CI chạy evaluation28.py trong Docker và kiểm tra lại TC18.1–2. Chưa có UAT độc lập, dữ liệu được phép và kết quả trên máy đích. Hoãn phát hành.

## Sprint 27 · feat/sprint-27 từ db7b315

R27.1–3 tách LibraryTable, Choices, PlanDetail và contracts.ts. Thêm API retry và tests/sprint27.spec.js. npm run typecheck bắt TS2322 trên bản đổi kiểu. Build đạt. Pytest tests/test_plans.py đạt 8 ca, Ruff đạt. Playwright Chrome trên build sau sửa focus menu đạt 19, bỏ qua E5. Kiểm tra CI trên PR trước khi hợp nhất. Chưa thử thiết bị thật hoặc phát hành.

## Sprint 26 · feat/sprint-26 từ abe4215

R26.1–3 xem docs/ops26.md, tests/drill26.py, telemetry.py, rollback26.sh, lab26.yml. cfn-lint và docker compose config đạt. pytest test_telemetry đạt với Moto SNS/SQS. SQLite đạt 251 ca. PR #21 lần 51980326278 phục hồi 2 tệp, 2 mô hình và 1 lần rút quyền. Quay lui 12 giây. Chạy lại CI sau khi sửa cảnh báo SQLAlchemy và thêm ca mất tệp, hỏng mô hình. Không chạy AWS thật hoặc duyệt triển khai thực.

## Sprint 25 · feat/sprint-25 từ 1beb16c

R25.1–3 thêm aws-lab.yml, compose.aws.yml, scripts/lab25.sh, services/originals.py, copy_originals và verify_originals. Đã chạy cfn-lint, docker compose config, Ruff và 27 unittest scripts đạt. Pytest SQLite với Moto đạt 250 ca sau khi sửa chỗ gọi role_client, để OCR tiếng Việt cho CI. Kiểm tra CI trên PR trước khi hợp nhất. Chưa xác minh AWS thật.

## Sprint 24 · feat/sprint-24 từ cede5f4

R24.1–3 thêm models/plan.py, services/plans.py, routes/plans.py, migration 0020 và frontend/src/plans.jsx. Chạy pytest tests/test_plans.py tests/test_agent.py đạt 10 ca trên SQLite, unittest scripts đạt 27, Vite và Playwright agent.spec.js đạt. Đối chiếu kiểm thử đồng thời và migration qua CI. Chưa nâng DB đang dùng. Tiếp theo S25.

## Sprint 23 · feat/sprint-23 từ 2eaf0af

Thêm app/services/agent.py, api/routes/agent.py, frontend/src/agent.jsx và kiểm thử. Ruff, pytest tests/test_agent.py (3 đạt), build và Playwright agent.spec.js đạt cục bộ. Đối chiếu toàn bộ PostgreSQL và Docker qua CI. Không dùng provider thật. Chưa triển khai. Kế tiếp R24.1.

## Sprint 23 • Chuẩn bị Desktop 26/12/2026

Nhánh feat/sprint-23 từ main 2eaf0af. Thêm docs/sprint23 với kế hoạch, bộ mẫu và kết quả. Chạy alembic check, pytest, npm ci, vite build, Playwright, benchmark_search và python docs/sprint23/check_cases.py. Chi tiết tại [biên bản](../sprint23/VERIFICATION.md). 14 tình huống đã kiểm tra dữ liệu đầu vào. Chưa chạy API Sprint 23. Chưa đẩy nhánh. Tiếp theo R23.1.

## Sprint 22 • Cloud • feat/sprint-22

Cơ sở main afc4c99. R22.1–3 thêm API và giao diện answers, chia sẻ hạn mức provider với analysis, bổ sung phạm vi tìm E5 và trang đầu PDF. Không đổi schema. Chạy Ruff, Prettier, npm ci, npm run build, pytest tests/test_answers.py tests/test_analysis.py tests/test_semantic.py, Chromium answers.spec.js với E5 và pgvector thật trên DB tạm. TC22.1–3 kiểm tra TXT, PDF hai trang, thiếu nguồn, sai quyền, phiên bản và ranh giới tháng. Chỉ dùng LLM giả lập. Xem CI của PR cho kiểm thử toàn bộ. Sau khi gộp tiếp tục S23.

## Sprint 21 • Cloud • feat/sprint-21

Cơ sở main 7a98971. R21.1–3 bổ sung models/chunk, services/semantic, API, frontend, migration 0019, compose.semantic.yml và docs/semantic.md. Chạy Ruff, Prettier, npm ci, npm run build, python -m unittest discover -s scripts, tests/verify_postgres.py, tests/test_semantic.py và benchmark_search. TC21.1–2 đạt trên PostgreSQL có pgvector. TC21.3 đo riêng từng phương pháp với E5 ONNX thật. Đã thử Chromium tìm chỗ ở từ tài khoản mới và mở đúng hợp đồng trên DB tạm. Xem CI của PR để xác nhận hồi quy. Chưa nghiệm thu dữ liệu thật hay tải lớn. Tiếp tục S22 sau khi gộp.

## Sprint 20 • Cloud • feat/sprint-20

Cơ sở main 3255999. R20.1–3 thêm analysis trong models, services, API và React, Alembic 0018, cấu hình và kiểm tra phát hành. Chạy Ruff, Prettier, npm ci, npm run build, Playwright TC20, python -m unittest discover -s scripts (27 đạt), pytest trên PostgreSQL với tests/test_analysis.py (15 đạt) và tests/verify_postgres.py (4 đạt). Kiểm tra CI của PR cho toàn bộ hồi quy. Không dùng khóa thật, tài liệu riêng hoặc dịch vụ tính phí. Chưa kiểm chứng nhà cung cấp thực hay nghiệm thu máy đích. Sau khi gộp, tiếp tục S21.

## Sprint 19 • Cloud • feat/sprint-19

Cơ sở main 583acc3 sau PR #13. R19.1 thêm labeled vào annotations/stats và sửa vòng tiến độ trong workspace.jsx. R19.2 cập nhật discovery.py và discovery.jsx để giữ tên, kiểm tra nguồn và đích, ghi trong một giao dịch. R19.3 nhận diện quốc hiệu, tiêu ngữ ở đầu văn bản trong services/discovery.py. Không đổi schema.

TC19.1–3 dùng dữ liệu tổng hợp. Chạy ruff check, ruff format --check, python -m pytest -q tests/test_annotations.py tests/test_discovery.py (18 đạt trên SQLite và PostgreSQL), npm ci, npm run build, Prettier và Playwright trên Chromium (hai ca TC19 đạt). Giao diện mô phỏng 409 và các tỷ lệ để kiểm tra hiển thị, API kiểm tra thay đổi văn bản, quyền, ghi lặp và số đếm thật. Xem CI của PR để xác nhận toàn bộ hồi quy. Chưa nghiệm thu người dùng thật hoặc máy đích. Tiếp tục S20 sau khi gộp.

## Hồ sơ 3.0 • Cloud • docs/ai-platform-19-28

Cơ sở main 5fb492a sau PR #12. Chỉ cập nhật README, CHANGELOG, docs/ai-platform.md và docs/memory. Hồ sơ riêng trên Drive gồm SRS, SAD, QA, Excel, đánh giá và sơ đồ. Đối chiếu mã R19.1–R28.3 với TC và kiểm tra liên kết bằng Python, git diff --check. Không chạy lại ứng dụng vì không thay mã. Tiếp tục TC19.1. Không có thay đổi hạ tầng, schema hoặc phát hành.

## Sprint 18 • Cloud • sprint/18-release-validation

Cơ sở main cad4669 sau PR #11. R18.1–3 cập nhật scripts, frontend/edge.conf, CI, backend/app/scripts/pilot_baseline.py, tài liệu và mẫu CSV. Giữ Alembic 0017. npm ci và npm run build đạt. Docker cục bộ hết dung lượng khi dựng lớp image nên dùng PostgreSQL 16, Caddy và Nginx chạy trực tiếp trên loopback. scripts/acceptance.py đạt 200 lượt đọc. scripts/recovery_lab.py phục hồi 80 tệp và dự đoán. python -m unittest discover -s scripts đạt 27. Ruff và git diff --check đạt. Chi tiết [nghiệm thu](../acceptance.md). Chưa có tên miền staging, người thử hay dữ liệu thực. Kiểm tra CI và tiếp tục TC18.1–3 trước khi duyệt phát hành.

## Sprint 16 • Desktop • sprint/16-document-lifecycle

Cơ sở main 7b7a060 sau PR #9. R16.1–3 cập nhật routes/documents, services/lifecycle, quyền, dataset và training, Alembic 0016, PDF.js, giao diện, Nginx, kiểm thử, scripts, README và CHANGELOG. Xóa mềm giữ tài liệu và liên kết. Xóa trực tuyến chặn khi còn tham chiếu, có thể thử lại nếu lỗi lưu trữ.

python -m pytest -q trên SQLite tách biệt đạt 201 sau khi tách kiểm thử xóa mềm và xóa hẳn. Ruff đạt. python -m unittest discover -s scripts đạt 22. npm ci với ignore-scripts và Vite build đạt. Kiểm tra Actions cho PostgreSQL, migration, Chromium và Docker staging. Chưa nâng DB thật. Thử phục hồi trước triển khai và tiếp tục TC17.1.

## Sprint 15 • Desktop • sprint/15-search-library

Cơ sở main f0bf252 sau PR #7. R15.1–3 cập nhật routes/documents, services/library, model, schema, Alembic 0015, workspace.jsx, CSS, tests, scripts kiểm tra và đóng gói, README, CHANGELOG và docs. Bổ sung kiểm thử PDF có lớp chữ, lọc nhãn, quyền, phân trang và đăng nhập lại.

SQLite tách biệt với python -m pytest -q đạt 195. python -m unittest discover -s scripts đạt 22. Đối chiếu GitHub Actions cho PostgreSQL, migration, Chromium và Docker staging. Chưa nâng dữ liệu thật hoặc đo tải kho lớn. Sau khi gộp, tiếp tục TC16.1.

## Sprint 14 • Desktop • Đồng bộ PR #7

Tích hợp main 65317fa vào sprint/14-discovery bce1bc4. Giải quyết bốn xung đột trong docs/memory gồm CURRENT_STATUS, NEXT_TASKS, DECISIONS và SESSION_LOG. Giữ R14.1–3 và hai bản sửa của PR #8. Không đổi mã ứng dụng khi giải quyết xung đột. Kiểm tra bằng git diff --check và python -m unittest discover -s scripts. Đối chiếu [CI của PR #7](https://github.com/phucdang03/DocClassifier/pull/7/checks) cho PostgreSQL, Chromium và Docker staging trước khi gộp. Không nâng DB thật. Tiếp theo là TC15.1.

## Sprint 14 • Cloud • sprint/14-discovery

Cơ sở main 9152cc8 sau PR #6. R14.1–3 cập nhật backend/app/api/routes, services/discovery.py, scripts/benchmark_discovery.py, backend/tests, frontend/src, frontend/tests, README, CHANGELOG và docs/discovery.md. Giữ schema 0014. TF-IDF và E5 đạt Hit@3 lần lượt 12 và 16 trên 16 câu tổng hợp. Chỉ TF-IDF chạy trong ứng dụng.

python -m pytest -q đạt 190 ca trên SQLite và 190 trên PostgreSQL 16 thử nghiệm. python -m pytest -q tests/verify_postgres.py đạt 4 ca. Sau chỉnh thứ tự khóa và bổ sung kiểm tra danh mục thay đổi, chạy lại tests/test_discovery.py đạt 5 trên mỗi hệ. Ruff check, format, npm ci, npm run build, npm test trên bản build với Chromium hệ thống (8 ca), Prettier, git diff --check và liên kết tài liệu đều đạt. Không dùng dữ liệu thật. Chưa chạy Docker staging cục bộ. Kiểm tra CI và tiếp tục TC15.1 sau khi gộp.

## Sprint 10.9 • Desktop • sprint/10.9-release-stabilization

Cơ sở main 9152cc8, sau Sprint 13. Hỗ trợ một phần R18.1 và TC18.1. Sửa Caddyfile, compose HTTPS, frontend Nginx và scripts/operations.py. Thêm kiểm tra vào CI, cập nhật docs và CHANGELOG. Không đổi schema.
Trên nền d3b6e5c, thử Docker tách biệt với scripts/check_production.py --running, check_https.py và check_edge.py đạt trên localhost, gồm cổng 8109 và hai IP qua TLS. Trên 9152cc8 kèm bản sửa, python -m unittest discover -s scripts đạt 22, Ruff check và format scripts đạt. Xem Actions để xác nhận lại staging, PostgreSQL và Chromium. Chưa triển khai lên máy đích hoặc chạy đo tải.

## Sprint 13 • Cloud • sprint/13-personal-sets

Cơ sở main c7e1dde sau PR #5. R13.1–3 cập nhật backend/app, Alembic 0014, backend/tests, frontend/src và tests, scripts, README, CHANGELOG và tài liệu. Giữ bộ cũ là bộ chung. Tách quyền tạo, đọc, sửa và gán nhãn. Chặn dùng bộ riêng cho huấn luyện chung.

Trên môi trường thử riêng, python -m pytest -q đạt 186 trên SQLite và 186 trên PostgreSQL 16. python -m pytest -q tests/verify_postgres.py đạt 4, gồm chặn downgrade có dữ liệu riêng. Bổ sung hai xác nhận TC13.3 rồi chạy lại test_personal_sets.py trên SQLite đạt 2. Ruff check và format đạt. python -m unittest discover -s scripts đạt 19. npm ci, npm run build và npm test với Chromium hệ thống trên bản build đạt 7. Liên kết nội bộ và git diff --check đạt. Chưa thử Docker staging hay DB thực. Kiểm tra CI, thử nâng bản sao trước khi phát hành. Tiếp tục TC14.1 sau khi gộp.

## Sprint 12 • Cloud • sprint/12-personal-labels
Cơ sở main 5f8f49a sau PR #4. R12.1–3 cập nhật backend/app, Alembic 0013, backend/tests, frontend/src, frontend/tests, scripts, README, CHANGELOG và docs/privacy.md. Phản hồi AI lưu riêng, có thể sửa trong khi duyệt bản chia sẻ. Rút quyền theo tài liệu và bộ nhãn. Giữ lịch sử, chặn dữ liệu và mô hình chịu ảnh hưởng.

- Backend Python 3.12 chạy `python -m pytest -q` trên SQLite và PostgreSQL 16, mỗi môi trường đạt 184 ca. `python -m pytest -q tests/verify_postgres.py` đạt 4 ca, gồm nâng bản sao 0012 chứa đủ trạng thái và thử hai giao dịch ghi cùng revision. Sau khi chỉnh bộ đếm, chạy lại 28 ca liên quan trên SQLite và 32 trên PostgreSQL gồm migration. Ruff, kiểm tra định dạng và 19 kiểm thử scripts đạt.
- Frontend chạy npm ci, Prettier, npm run build và 6 kiểm thử Playwright trên bản build với Chromium hệ thống, Node 24 cục bộ. Đã thử chuyển tài khoản, duyệt, sửa nhãn riêng, tải lại trang và rút quyền với mẫu đã huấn luyện. Kiểm tra liên kết nội bộ và git diff --check.
- Dữ liệu kiểm thử tách biệt. Không đưa cấu hình trình duyệt cục bộ, dữ liệu hay môi trường thử lên Git. Xem CI cho Node 22 và Docker staging. Chưa nâng DB thật, chưa diễn tập phục hồi trên máy đích. Cần thống nhất thời hạn lưu. Tiếp theo xem PR, đồng bộ sau khi gộp và thực hiện R13.1.


## Sprint 11 • Cloud • sprint/11-privacy
Cơ sở main b3a191a sau PR #3. R11.1–3 thay đổi backend/app, backend/alembic, backend/tests, frontend/src, frontend/tests, scripts, README, CHANGELOG và docs/privacy.md. Cập nhật quyền chủ kho, hàng chờ duyệt riêng, xác nhận khi gửi và cách ly nguồn cũ. Xem CURRENT_STATUS và KNOWN_ISSUES trước khi nâng cấp.

- Backend Python 3.12 chạy `python -m pytest -q` trên SQLite và PostgreSQL 16, mỗi môi trường đạt 179 ca. `python -m pytest -q tests/verify_postgres.py` đạt 3 ca. Chạy lại 53 ca PostgreSQL liên quan sau điều chỉnh cuối. Ruff check, format và 19 kiểm thử scripts đạt.
- Thử riêng trên schema dùng một lần dựng từ chuỗi migration gốc của Cloud 0007. Kiểm tra bị chặn trước khi chạy upgrade, revision, danh sách bảng và bản ghi mẫu giữ nguyên. Không sao chép migration đó vào Git.
- Frontend dùng Node 24 cục bộ, npm ci, Prettier, npm run build và 5 kiểm thử Playwright trên bản build với Chromium hệ thống. CI kiểm tra Node 22 và Docker staging. Kiểm tra git diff --check và liên kết tài liệu.
- Không chạy trên dữ liệu thật, chưa diễn tập HTTPS, tải và phục hồi trên máy đích. Không đưa môi trường thử, bản sao DB hay cấu hình trình duyệt cục bộ vào Git. Tiếp theo xem PR, đồng bộ sau khi gộp và làm R12.1.

## Cloud • docs/readme-refresh
Cơ sở dcfc387. Cập nhật README, xác nhận PR #2 đã gộp và đối chiếu hướng dẫn đăng nhập lại sau cấp quyền. Kiểm tra liên kết nội bộ và git diff --check. Chỉ sửa tài liệu. Tiếp theo R11.1.

## Sprint 10.8 • Cloud • docs/sprint-10-8-handoff
Cơ sở d3b6e5c. Đọc mã, đối chiếu CI, chạy lại backend, build, trình duyệt và benchmark. Thêm AGENTS.md cùng docs/memory. Không đổi mã chạy, DB hay cấu hình triển khai. Xem REVIEW.md để biết lệnh và kết quả. Tiếp theo R11.1.

## Mẫu ghi phiên mới
Ngày và môi trường • nhánh và commit cơ sở • mã việc • tệp và quyết định • test đạt hoặc lỗi • phần chưa đẩy • bước tiếp theo.

## Sprint 17

Nhánh sprint/17-background-jobs-ocr từ f7d12af. Xem docs/jobs.md, backend/app/services/jobs.py, extraction.py và frontend/src/jobs.jsx. Chạy pytest -q trên SQLite đạt 205, bỏ qua 2 ca OCR Linux. Chạy lại CI sau khi chỉnh thử lại và thời gian theo dõi. Kiểm tra Docker, PostgreSQL, Chromium và CER trong GitHub Actions. Chưa nâng môi trường thật. Tiếp theo xem NEXT_TASKS.md.
