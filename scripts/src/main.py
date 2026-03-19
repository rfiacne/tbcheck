"""
SIPF 数据报送自动化巡检 - 主程序
优化版：登录后通过 UI 表格提取数据（绕过 API 编码问题）
"""
import time
import sys
from src.logger import get_logger
from src.config import Config
from src.browser_manager import BrowserManager
from src.auth import AuthManager
from src.scraper import Scraper
from src.api_client import format_data_as_markdown, analyze_status
from src.alerter import Alerter

logger = get_logger()


def execute_inspection():
    """执行单次巡检：登录 -> 导航到表格页面 -> 从 UI 提取数据"""
    with BrowserManager() as manager:
        page = manager.page

        # 1. 登录
        auth = AuthManager(page)
        auth.login()
        time.sleep(0.5)  # 短暂等待确保 session 生效

        # 2. 导航到数据处理情况页面
        scraper = Scraper(page)
        scraper.navigate_to_data_status()
        time.sleep(2)  # 等待表格加载

        # 3. 从 UI 表格提取数据
        data = scraper.extract_table_data_from_ui()

        # 4. 格式化为 Markdown
        markdown_output = format_data_as_markdown(data)
        print("\n" + "=" * 60)
        print(markdown_output)
        print("=" * 60 + "\n")

        # 5. 分析状态并发送告警
        is_success, failed_list = analyze_status(data)

        if is_success:
            logger.info("巡检完成: 全部处理成功")
            Alerter.alert_success(
                f"**执行时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"**巡检节点**: SIPF 数据报送处理情况\n"
                f"**结果**: 全部处理成功 ({data.get('total', 0)} 条记录)"
            )
        else:
            logger.error(f"巡检完成: 发现 {len(failed_list)} 个异常")

            # 构建异常详情
            failed_str = ""
            for i, f in enumerate(failed_list, 1):
                failed_str += f"{i}. `{f.get('file_code', 'Unknown')}` -> **{f.get('state', 'Unknown')}**\n"

            Alerter.alert_error(
                f"**执行时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"**巡检节点**: SIPF 数据报送处理情况\n"
                f"**异常数量**: {len(failed_list)}\n"
                f"**异常详情**:\n{failed_str}"
            )

        # 返回数据供外部使用
        return data


def main():
    logger.info("初始化 SIPF 数据报送巡检...")

    try:
        Config.validate()
    except Exception as e:
        logger.critical(f"配置验证失败: {e}")
        sys.exit(1)

    retry_count = Config.RETRY_COUNT
    attempt = 0

    while attempt < retry_count:
        attempt += 1
        logger.info(f"开始巡检尝试 {attempt}/{retry_count}...")

        try:
            data = execute_inspection()
            logger.info("巡检周期完成")

            # 保存结果到文件
            _save_result(data)

            break

        except Exception as e:
            logger.error(f"巡检尝试 {attempt} 失败: {e}")

            if attempt >= retry_count:
                logger.critical(f"连续 {retry_count} 次失败，终止运行")
                Alerter.alert_error(
                    f"**执行时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"**系统崩溃告警**: 自动化检查脚本连续报错 {retry_count} 次\n"
                    f"**错误信息**: `{e}`"
                )
                sys.exit(1)
            else:
                backoff = 5 * attempt
                logger.warning(f"{backoff} 秒后重试...")
                time.sleep(backoff)


def _save_result(data: dict):
    """保存结果到 JSON 文件"""
    import json
    from pathlib import Path

    result_dir = Path(Config.SNAPSHOT_DIR) / "results"
    result_dir.mkdir(parents=True, exist_ok=True)

    timestamp = time.strftime("%Y%m%d-%H%M%S")
    result_file = result_dir / f"status_{timestamp}.json"

    with open(result_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    logger.info(f"结果已保存: {result_file}")


if __name__ == "__main__":
    main()