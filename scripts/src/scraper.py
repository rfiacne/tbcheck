import datetime
import time
from typing import List, Tuple, Dict, Any
from playwright.sync_api import Page, ElementHandle
from src.logger import get_logger
from src.config import Config

logger = get_logger()

class Scraper:
    def __init__(self, page: Page):
        self.page = page
    
    def extract_table_data_from_ui(self) -> Dict[str, Any]:
        """
        从 UI 表格直接提取数据（绕过 API 编码问题）
        
        Returns:
            {
                "total": int,
                "rows": [
                    {
                        "FILE_CODE": "A01",
                        "FILE_CHECK_TIME": "...",
                        "FILE_LOAD_TIME": "...",
                        "TODAY": "1",
                        "YESDAY": "1",
                        "DIV": "0",
                        "STATE": "处理成功"
                    }
                ]
            }
        """
        logger.info("开始从 UI 表格提取数据...")
        
        # 等待表格加载
        time.sleep(3)
        
        target_frame = None
        
        # 查找包含数据的 frame - 寻找 FileDealMan 相关的
        for _ in range(10):
            for frame in self.page.frames:
                try:
                    url = frame.url or ""
                    # 优先找 FileDealMan.jsp 的 frame
                    if "FileDealMan" in url:
                        target_frame = frame
                        logger.info(f"找到目标 frame (FileDealMan): {url}")
                        break
                    # 备选：找包含"处理状态"文本的 frame
                    if frame.locator("text='处理状态'").count() > 0:
                        target_frame = frame
                        break
                except Exception:
                    pass
            if target_frame:
                break
            time.sleep(1)
        
        if not target_frame:
            logger.error("未找到数据表格所在的 frame")
            return {"total": 0, "rows": [], "error": "Table frame not found"}
        
        # 获取所有表格
        tables = target_frame.locator("table").all()
        logger.info(f"找到 {len(tables)} 个 table 元素")
        
        # 找到正确的表格（包含 FILE_CODE 或 A01 等文件代码）
        target_table = None
        for i, table in enumerate(tables):
            text = table.inner_text()
            # 检查是否包含文件代码格式 (A01, A02 等)
            if "A01" in text or "A02" in text or "FILE_CODE" in text.upper() or "文件代码" in text:
                target_table = table
                logger.info(f"找到目标表格 {i}: 包含文件代码数据")
                break
        
        if not target_table:
            logger.error("未找到包含文件代码的表格")
            # 保存截图用于调试
            self.page.screenshot(path="logs/snapshots/table_not_found.png")
            return {"total": 0, "rows": [], "error": "Target table not found"}
        
        # 获取表格所有行
        trs = target_table.locator("tr").all()
        logger.info(f"目标表格找到 {len(trs)} 个 tr 元素")
        
        # 实际表头顺序：文件 | 处理状态 | 校验完成时间 | 今日数据行数 | 上一日数据行数 | 相差数
        # 注意：UI 表格没有"加载时间"列
        
        # 提取数据行
        rows_data = []
        for i, tr in enumerate(trs):
            tds = tr.locator("td").all_inner_texts()
            
            if not tds or len(tds) < 5:
                continue
            
            # 清理数据 - 去除多余空白
            tds = [td.strip().replace('\n', '').replace('\t', '') for td in tds]
            
            # 跳过表头行和无效行
            first_cell = tds[0]
            if not first_cell:
                continue
            if "文件" in first_cell and "处理状态" in "".join(tds):
                logger.info(f"跳过表头行: {tds}")
                continue
            if "金元证券" in first_cell or "已完成" in first_cell:
                logger.debug(f"跳过统计行: {first_cell[:50]}...")
                continue
            if first_cell.isdigit() and len(tds) == 1:
                # 分页行
                continue
            
            # 构建行数据 - 直接按位置映射
            row = {
                "FILE_CODE": tds[0] if len(tds) > 0 else "",
                "STATE": tds[1] if len(tds) > 1 else "",
                "FILE_CHECK_TIME": tds[2] if len(tds) > 2 else "",
                "FILE_LOAD_TIME": "-",  # UI 表格没有这个字段
                "TODAY": tds[3] if len(tds) > 3 else "",
                "YESDAY": tds[4] if len(tds) > 4 else "",
                "DIV": tds[5] if len(tds) > 5 else ""
            }
            
            # 只添加有效行（FILE_CODE 格式正确，以字母开头）
            if row["FILE_CODE"] and row["FILE_CODE"][0].isalpha():
                rows_data.append(row)
                logger.debug(f"提取行: {row}")
        
        logger.info(f"从 UI 表格提取了 {len(rows_data)} 条记录")
        
        return {
            "total": len(rows_data),
            "rows": rows_data
        }

    def check_system_date(self) -> bool:
        """Verify the system date in the UI matches today's date."""
        # Generic locator for date - adjust for SIPF specifics
        date_selector = ".system-date, #sysDate, .header-date"
        try:
            date_text = self.page.locator(date_selector).first.inner_text()
            today_str = datetime.datetime.now().strftime("%Y-%m-%d")
            if today_str in date_text:
                logger.info(f"System date validated successfully: {date_text}")
                return True
            else:
                logger.warning(f"System date mismatch! Found: {date_text}, Expected: {today_str}")
                return False
        except Exception as e:
            logger.warning(f"Could not locate or parse system date: {e}")
            # Non-blocking error currently, depending on strictness
            return True

    def navigate_to_data_status(self):
        """Navigate to the Data Processing Status page using UI menus."""
        logger.info("Navigating through UI menus: 【更多】 -> 【数据报送】 -> 【数据处理情况】")
        try:
            # 兼容 hover 或 click 触发菜单
            self.page.locator("text='更多'").first.hover(timeout=5000)
            self.page.locator("text='更多'").first.click(timeout=5000)
            self.page.wait_for_timeout(1000)  # 等待菜单展开

            self.page.locator("text='数据报送'").first.hover(timeout=5000)
            self.page.locator("text='数据报送'").first.click(timeout=5000)
            self.page.wait_for_timeout(1000)

            self.page.locator("text='数据处理情况'").first.click(timeout=5000)
            self.page.wait_for_timeout(3000)  # 等待新标签页或 iframe 内容加载
        except Exception as e:
            logger.error(f"UI menu navigation failed: {e}")
            raise RuntimeError(f"Could not open '数据处理情况' menu: {e}")

    def extract_status(self) -> Tuple[bool, List[dict]]:
        """Extract table rows and return overall status + list of failed files."""
        # The table may be inside an iframe (very common for this type of UI)
        table_selector = "table" # We will look for table containing "处理状态"

        logger.info("Looking for the data table...")
        target_frame = None
        target_table = None

        # Poll to find the table since it might take a moment to load
        for _ in range(15):
            for frame in self.page.frames:
                try:
                    # Look for headers that match our table
                    if frame.locator("text='处理状态'").count() > 0:
                        target_frame = frame
                        target_table = frame.locator("table").filter(has_text="处理状态").last
                        break
                except Exception:
                    pass
            if target_frame and target_table:
                break
            self.page.wait_for_timeout(1000)

        if not target_table:
            logger.error("Could not find the '处理状态' data table in any iframe.")
            return False, [{"file_name": "Unknown", "status": "Table Not Found", "message": "Failed to locate data table"}]

        # Use target_frame to gather all trs and rely on python heuristics to skip layout and header trs
        rows = target_frame.locator("tr").all()

        logger.info(f"Found {len(rows)} data rows to process.")
        failed_files = []

        for i, row in enumerate(rows):
            cols = row.locator("td").all_inner_texts()
            if len(cols) < 2:
                continue

            # Extract file name and status based on the image format
            # cols[0] is typically the file (e.g. A01), cols[1] is status
            file_name = cols[0].strip()
            status = cols[1].strip() if len(cols) > 1 else "Unknown"

            logger.debug(f"Row {i}: File={file_name}, Status={status}")

            if status != "处理成功":
                # Skip header rows, pagination, datepickers, or irrelevant rows
                if "文件" in file_name or not file_name or status == "处理状态" or len(file_name) > 10:
                    continue
                if status.isdigit() or status in ["关闭", "错误明细"] or not status:
                    continue
                logger.error(f"Anomaly detected! File: {file_name}, Status: {status}")
                failed_files.append({
                    "file_name": file_name,
                    "status": status
                })

        is_success = len(failed_files) == 0
        return is_success, failed_files