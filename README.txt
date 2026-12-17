校园失物招领 Windows x64 便携版

【启动方法】
1. 将压缩包完整解压到可写目录（路径建议不含中文）。请勿从压缩软件预览窗口直接启动。
2. 双击 start_portable.bat。首次初始化约需 30~40 秒（数据库迁移、演示数据、模型加载）。
3. 启动完成后浏览器会自动打开 http://127.0.0.1:5188/#/board ；使用期间保留黑色启动窗口。
4. 若 5188 已被占用，在当前目录运行 start_portable.bat --port 5189。
5. 如浏览器未自动弹出，请手动打开 http://127.0.0.1:5188/#/board 。

【演示账号（固定）】
管理员 admin：  学号 trade_demo_admin   密码 Demo!q00oehbG13RWT-1_
拾得者 finder： 学号 trade_demo_finder  密码 Demo!oYrfODun6uVUJ5I5
失主/买家 buyer：学号 trade_demo_buyer   密码 Demo!X02CP3yYIAQXYYHu
（账号同时保存在 .local/trade-demo-accounts.json，以该文件为准。）

【交接演示：双码交叉验证】
首次启动已预置一条“认领中”的匹配：#1 水杯（失主“图书馆丢失的水杯” ↔ 拾得者“水杯”，约 71 分）。
1. 用 buyer 登录，进入左侧“交接确认”，选择“#1 水杯 · 匹配度 71%”。
2. 另开无痕窗口用 finder 登录，进入“交接确认”，选择同一条匹配。
3. 双方各点“生成交接码”，各得到 4 位码（有效期 60 秒）。
4. 失主在“失主端”输入拾得者码并点“失主端验证”；拾得者在“拾得者端”输入失主码并点“拾得者端验证”。
5. 两端都验证通过即完成交接。错码双方合计 5 次会锁定，需双方重新点“生成交接码”后重来；过期也需重新生成。

【测试文档】
docs/testing/TestPlan_and_8minPPT_Plan.docx  —— 测试计划、87 条系统用例、缺陷清单与答辩口径
docs/testing/TestExecutionRecord.csv         —— 87 条用例执行结果与实测记录

【其他说明】
CPU 运行。本包自带 Python、依赖和已构建的前端。只监听本机。
账号、配置、数据库和上传图片在运行时生成于解压目录。

模型来源
SmartFind YOLOv8 https://github.com/luiskeine/SmartFind-yolov5-integration/blob/master/models/best.pt
YOLO-World https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8s-world.pt
CLIP ViT-B/32 https://github.com/openai/CLIP
第三方组件见 docs/third-party-notices.md 以及 runtime/Lib/site-packages 内的许可证文件。
公开分发前应自行核对第三方权重和依赖的许可。SmartFind 权重未查到明确的再分发说明。