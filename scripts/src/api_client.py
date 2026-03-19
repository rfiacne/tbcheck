"""
SIPF API 客户端 - 直接调用接口获取数据报送情况
"""
import json
import time
from typing import Optional, Dict, Any, List
from playwright.sync_api import Page
from src.logger import get_logger
from src.config import Config

logger = get_logger()


class SIPFAPIClient:
    """SIPF 系统 API 客户端"""

    # API 端点
    DATA_STATUS_API = "http://www.sipf.com.cn/jhpt/FileDealMan/getGridGl.action"

    def __init__(self, page: Page):
        self.page = page
        self.base_url = Config.SIPF_BASE_URL

    def fetch_data_status(self) -> Dict[str, Any]:
        """
        调用 API 获取数据报送处理情况
        
        Returns:
            API 响应数据，例如:
            {
                "total": 1,
                "rows": [
                    {
                        "FILE_CODE": "A01",
                        "FILE_CHECK_TIME": "2026-03-18 21:00:25.0",
                        "FILE_LOAD_TIME": "2026-03-18 22:58:03.0",
                        "TODAY": "1",
                        "YESDAY": "1",
                        "DIV": "0",
                        "STATE": "处理成功"
                    }
                ]
            }
        """
        # 优先使用页面上下文方式（浏览器自动处理编码）
        return self.fetch_data_status_via_evaluate()

    def fetch_data_status_via_request(self) -> Dict[str, Any]:
        """使用 page.request 发送请求（可能有编码问题）"""
        logger.info(f"调用 API (POST via request): {self.DATA_STATUS_API}")

        try:
            response = self.page.request.post(self.DATA_STATUS_API)

            if not response.ok:
                error_text = response.text()
                logger.error(f"API 请求失败: HTTP {response.status}")
                return {"total": 0, "rows": [], "error": f"HTTP {response.status}"}

            # 获取原始字节，尝试多种编码
            body = response.body()
            
            for encoding in ['gbk', 'utf-8', 'gb2312', 'gb18030']:
                try:
                    text = body.decode(encoding)
                    if '处理成功' in text or '处理失败' in text or '????' not in text:
                        data = json.loads(text)
                        logger.info(f"API 响应成功 (编码: {encoding}): {len(data.get('rows', []))} 条")
                        return data
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
            
            # 默认解析
            data = response.json()
            return data

        except Exception as e:
            logger.error(f"API 请求异常: {e}")
            return {"total": 0, "rows": [], "error": str(e)}

    def fetch_data_status_via_evaluate(self) -> Dict[str, Any]:
        """
        通过页面上下文调用 API，获取原始字节数据
        """
        logger.info(f"通过页面上下文调用 API (POST): {self.DATA_STATUS_API}")

        try:
            # 在浏览器上下文中执行 POST 请求，获取 ArrayBuffer
            result = self.page.evaluate(f'''
                async () => {{
                    try {{
                        const response = await fetch("{self.DATA_STATUS_API}", {{
                            method: "POST",
                            headers: {{
                                "Content-Type": "application/x-www-form-urlencoded"
                            }}
                        }});
                        const buffer = await response.arrayBuffer();
                        // 转换为字节数组
                        const bytes = Array.from(new Uint8Array(buffer));
                        return {{ success: true, bytes: bytes }};
                    }} catch (e) {{
                        return {{ success: false, error: e.toString() }};
                    }}
                }}
            ''')

            if result.get("success"):
                bytes_list = result.get("bytes", [])
                raw_bytes = bytes(bytes_list)
                
                # 找到 STATE 字段的原始字节
                state_marker = b'"STATE"'
                idx = raw_bytes.find(state_marker)
                if idx >= 0:
                    # 打印 STATE 附近 50 字节
                    logger.info(f"STATE 字节位置: {idx}, 周围字节: {raw_bytes[idx:idx+50]}")
                
                # 尝试多种编码解析
                for encoding in ['gbk', 'gb2312', 'gb18030', 'utf-8']:
                    try:
                        text = raw_bytes.decode(encoding)
                        # 检查 STATE 字段的值
                        if 'STATE' in text:
                            import re
                            state_match = re.search(r'"STATE"\s*:\s*"([^"]*)"', text)
                            if state_match:
                                logger.info(f"STATE 原始值 (编码 {encoding}): {repr(state_match.group(1))}")
                        
                        data = json.loads(text)
                        logger.info(f"API 响应成功 (编码: {encoding}): 共 {len(data.get('rows', []))} 条记录")
                        return data
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        continue
                
                logger.error("无法解析 API 响应数据")
                return {"total": 0, "rows": [], "error": "编码解析失败"}
            else:
                logger.error(f"API 请求失败: {result.get('error')}")
                return {"total": 0, "rows": [], "error": result.get("error")}

        except Exception as e:
            logger.error(f"API 请求异常: {e}")
            return {"total": 0, "rows": [], "error": str(e)}


def format_data_as_markdown(data: Dict[str, Any]) -> str:
    """
    将 API 数据格式化为 Markdown 表格
    
    Args:
        data: API 响应数据
        
    Returns:
        Markdown 格式的表格字符串
    """
    if "error" in data and data.get("rows") is None:
        return f"❌ **获取数据失败**: {data.get('error')}"

    total = data.get("total", 0)
    rows = data.get("rows", [])

    if total == 0 or not rows:
        return "📊 **数据报送情况**: 暂无数据"

    # 构建表头
    headers = ["文件代码", "校验时间", "加载时间", "今日", "昨日", "差额", "状态"]
    
    # 构建表格
    lines = [
        f"## 📊 SIPF 数据报送处理情况",
        f"",
        f"**总记录数**: {total}",
        f"",
        "| 文件代码 | 校验时间 | 加载时间 | 今日 | 昨日 | 差额 | 状态 |",
        "|:--------:|:--------:|:--------:|:----:|:----:|:----:|:----:|"
    ]

    # 统计成功/失败数量
    success_count = 0
    fail_count = 0

    for row in rows:
        file_code = row.get("FILE_CODE", "-")
        check_time = row.get("FILE_CHECK_TIME", "-")
        load_time = row.get("FILE_LOAD_TIME", "-")
        today = row.get("TODAY", "-")
        yesday = row.get("YESDAY", "-")
        div = row.get("DIV", "-")
        state = row.get("STATE", "-")

        # 状态图标
        if state == "处理成功":
            status_icon = f"✅ {state}"
            success_count += 1
        else:
            status_icon = f"❌ {state}"
            fail_count += 1

        lines.append(f"| {file_code} | {check_time} | {load_time} | {today} | {yesday} | {div} | {status_icon} |")

    # 添加汇总
    lines.append("")
    lines.append("---")
    lines.append(f"**汇总**: ✅ 成功 {success_count} 条 | ❌ 失败 {fail_count} 条")

    return "\n".join(lines)


def analyze_status(data: Dict[str, Any]) -> tuple[bool, List[Dict]]:
    """
    分析数据状态，返回是否全部成功及失败列表
    
    Args:
        data: API 响应数据
        
    Returns:
        (is_all_success, failed_list)
    """
    if "error" in data:
        return False, [{"file_code": "API_ERROR", "error": data.get("error")}]

    rows = data.get("rows", [])
    failed_list = []

    for row in rows:
        state = row.get("STATE", "")
        if state != "处理成功":
            failed_list.append({
                "file_code": row.get("FILE_CODE", "Unknown"),
                "state": state
            })

    return len(failed_list) == 0, failed_list