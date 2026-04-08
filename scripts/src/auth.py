import time
from pathlib import Path
from playwright.sync_api import Page, expect, Frame
from src.logger import get_logger
from src.config import Config

logger = get_logger()

class AuthManager:
    def __init__(self, page: Page):
        self.page = page
        self.captcha_debug_dir = Path(Config.SNAPSHOT_DIR) / "captcha"
        self.captcha_debug_dir.mkdir(parents=True, exist_ok=True)

    def _find_element_in_frames(self, selector: str) -> tuple[Frame, any] | tuple[None, None]:
        """
        在主页面和所有iframe中查找元素。
        返回 (frame, locator) 或 (None, None)
        """
        # 先在主页面查找
        try:
            if self.page.locator(selector).count() > 0:
                logger.debug(f"[诊断] 元素 {selector} 在主页面中找到")
                return self.page.main_frame, self.page.locator(selector).first
        except Exception as e:
            logger.debug(f"[诊断] 主页面查找 {selector} 失败: {e}")

        # 遍历所有iframe
        for frame in self.page.frames:
            if frame == self.page.main_frame:
                continue
            try:
                if frame.locator(selector).count() > 0:
                    logger.info(f"[诊断] 元素 {selector} 在iframe中找到: {frame.name or frame.url}")
                    return frame, frame.locator(selector).first
            except Exception as e:
                logger.debug(f"[诊断] iframe查找 {selector} 失败: {e}")

        return None, None

    def _diagnose_element(self, selector: str, element_type: str = "元素") -> dict:
        """
        诊断元素状态，返回详细信息。
        """
        diagnosis = {
            "selector": selector,
            "found": False,
            "in_iframe": False,
            "frame_info": None,
            "visible": False,
            "enabled": False,
            "readonly": False,
            "value": None,
            "attributes": {}
        }

        frame, locator = self._find_element_in_frames(selector)

        if locator is None:
            logger.warning(f"[诊断] {element_type} {selector} 未找到!")
            return diagnosis

        diagnosis["found"] = True
        diagnosis["in_iframe"] = frame != self.page.main_frame
        diagnosis["frame_info"] = frame.name if frame != self.page.main_frame else "main_frame"

        try:
            diagnosis["visible"] = locator.is_visible()
            diagnosis["enabled"] = locator.is_enabled()

            # 获取元素属性
            attrs_to_check = ["id", "name", "class", "type", "readonly", "disabled", "style", "onclick", "oninput"]
            for attr in attrs_to_check:
                try:
                    val = locator.get_attribute(attr)
                    if val:
                        diagnosis["attributes"][attr] = val
                except:
                    pass

            # 检查readonly状态
            readonly = locator.get_attribute("readonly")
            disabled = locator.get_attribute("disabled")
            diagnosis["readonly"] = readonly is not None
            diagnosis["disabled"] = disabled is not None

            # 获取当前值（如果是输入框）
            try:
                diagnosis["value"] = locator.input_value()
            except:
                try:
                    diagnosis["value"] = locator.inner_text()
                except:
                    pass

        except Exception as e:
            logger.error(f"[诊断] 获取 {element_type} {selector} 状态失败: {e}")

        return diagnosis

    def _log_diagnosis(self, diagnosis: dict, element_type: str = "元素"):
        """记录诊断结果"""
        if not diagnosis["found"]:
            logger.error(f"[诊断结果] {element_type} 未找到! 选择器: {diagnosis['selector']}")
        else:
            logger.info(f"[诊断结果] {element_type} 状态:")
            logger.info(f"  - 位置: {'iframe' if diagnosis['in_iframe'] else '主页面'} ({diagnosis['frame_info']})")
            logger.info(f"  - 可见: {diagnosis['visible']}")
            logger.info(f"  - 可用: {diagnosis['enabled']}")
            logger.info(f"  - 只读: {diagnosis['readonly']}")
            logger.info(f"  - 禁用: {diagnosis['disabled']}")
            if diagnosis["value"]:
                logger.info(f"  - 当前值: {diagnosis['value']}")
            if diagnosis["attributes"]:
                logger.info(f"  - 属性: {diagnosis['attributes']}")

    def _save_captcha_image(self, captcha_bytes: bytes, ocr_result: str, attempt: int = 0) -> str:
        """保存验证码图片用于调试"""
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        filename = f"captcha_{timestamp}_attempt{attempt}_{ocr_result}.png"
        filepath = self.captcha_debug_dir / filename
        with open(filepath, "wb") as f:
            f.write(captcha_bytes)
        logger.info(f"[诊断] 验证码图片已保存: {filepath}")
        return str(filepath)

    def _fill_with_events(self, locator, value: str, selector: str) -> bool:
        """
        使用多种方式尝试填入验证码，触发必要的事件。
        返回是否成功。
        """
        try:
            # 方法1: 使用type()模拟真实键盘输入
            logger.info(f"[诊断] 尝试方法1: type() 模拟键盘输入")
            locator.click()  # 先聚焦
            locator.clear()
            locator.type(value, delay=50)  # 50ms延迟模拟真实输入
            time.sleep(0.3)

            # 验证输入是否成功
            actual_value = locator.input_value()
            if actual_value == value:
                logger.info(f"[诊断] 方法1成功: 输入值 '{actual_value}' 已填入")
                return True
            logger.warning(f"[诊断] 方法1失败: 期望 '{value}', 实际 '{actual_value}'")

            # 方法2: 使用fill() + 手动触发事件
            logger.info(f"[诊断] 尝试方法2: fill() + dispatch events")
            locator.fill(value)
            # 触发input和change事件
            locator.dispatch_event("input")
            locator.dispatch_event("change")
            time.sleep(0.3)

            actual_value = locator.input_value()
            if actual_value == value:
                logger.info(f"[诊断] 方法2成功: 输入值 '{actual_value}' 已填入")
                return True
            logger.warning(f"[诊断] 方法2失败: 期望 '{value}', 实际 '{actual_value}'")

            # 方法3: 使用evaluate直接设置value
            logger.info(f"[诊断] 尝试方法3: evaluate 设置value属性")
            locator.evaluate(f"el => el.value = '{value}'")
            locator.dispatch_event("input")
            locator.dispatch_event("change")
            time.sleep(0.3)

            actual_value = locator.input_value()
            if actual_value == value:
                logger.info(f"[诊断] 方法3成功: 输入值 '{actual_value}' 已填入")
                return True
            logger.warning(f"[诊断] 方法3失败: 期望 '{value}', 实际 '{actual_value}'")

            # 方法4: 使用press_sequentially
            logger.info(f"[诊断] 尝试方法4: press_sequentially")
            locator.click()
            locator.clear()
            for char in value:
                self.page.keyboard.press(char)
                time.sleep(0.05)
            time.sleep(0.3)

            actual_value = locator.input_value()
            if actual_value == value:
                logger.info(f"[诊断] 方法4成功: 输入值 '{actual_value}' 已填入")
                return True

            logger.error(f"[诊断] 所有填入方法均失败! 最终值: '{actual_value}'")
            return False

        except Exception as e:
            logger.error(f"[诊断] 填入过程异常: {e}")
            return False

    def login(self):
        """Perform login to the SIPF system."""
        logger.info(f"Navigating to login page: {Config.SIPF_LOGIN_URL}")

        try:
            self.page.goto(Config.SIPF_LOGIN_URL, wait_until="domcontentloaded")

            # 等待页面完全加载
            logger.info("[诊断] 等待页面完全加载...")
            self.page.wait_for_load_state("networkidle", timeout=10000)

            # 诊断: 列出所有iframe
            logger.info(f"[诊断] 页面包含 {len(self.page.frames)} 个frame")
            for i, frame in enumerate(self.page.frames):
                frame_name = frame.name or "(unnamed)"
                frame_url = frame.url
                logger.info(f"[诊断] Frame {i}: name='{frame_name}', url='{frame_url}'")

            # Note: Selectors here might need to be adjusted based on the actual SIPF DOM
            # Currently using generic ids or names as placeholders
            logger.info("Filling credentials...")

            # 诊断: 检查用户名输入框
            username_selector = "#user"
            username_diagnosis = self._diagnose_element(username_selector, "用户名输入框")
            self._log_diagnosis(username_diagnosis, "用户名输入框")

            if not username_diagnosis["found"]:
                raise RuntimeError(f"用户名输入框 {username_selector} 未找到!")

            # Wait for username input to ensure page is loaded
            self.page.wait_for_selector(username_selector, state="visible", timeout=10000)

            # Fill username and password
            self.page.locator(username_selector).first.fill(Config.SIPF_USERNAME)
            self.page.locator("#pwd").first.fill(Config.SIPF_PASSWORD)
            logger.info("[诊断] 用户名和密码已填入")

            # Handle CAPTCHA - 增强诊断
            captcha_img_selector = "#jcaptcha"
            captcha_input_selector = "#jcaptchacode"

            # 诊断: 检查验证码图片
            logger.info("=" * 50)
            logger.info("[诊断] 开始验证码诊断...")
            captcha_img_diagnosis = self._diagnose_element(captcha_img_selector, "验证码图片")
            self._log_diagnosis(captcha_img_diagnosis, "验证码图片")

            # 诊断: 检查验证码输入框
            captcha_input_diagnosis = self._diagnose_element(captcha_input_selector, "验证码输入框")
            self._log_diagnosis(captcha_input_diagnosis, "验证码输入框")

            if not captcha_img_diagnosis["found"]:
                logger.warning("[诊断] 验证码图片未找到，可能此页面无需验证码")
            elif not captcha_input_diagnosis["found"]:
                logger.error("[诊断] 验证码输入框未找到!")
                raise RuntimeError("验证码输入框未找到，无法继续登录")
            else:
                # 验证码处理流程
                logger.info("[诊断] 开始处理验证码...")

                # 获取验证码图片
                frame, locator = self._find_element_in_frames(captcha_img_selector)
                if locator and locator.is_visible():
                    logger.info("CAPTCHA image found, processing with OCR...")

                    # 截取验证码图片
                    captcha_bytes = locator.screenshot()

                    # OCR识别
                    import ddddocr
                    ocr = ddddocr.DdddOcr(show_ad=False, beta=True)  # 使用 Beta 模型
                    ocr_result = ocr.classification(captcha_bytes)
                    logger.info(f"[诊断] OCR识别结果: '{ocr_result}'")


                    # 获取验证码输入框
                    input_frame, input_locator = self._find_element_in_frames(captcha_input_selector)

                    if input_locator is None:
                        logger.error("[诊断] 无法找到验证码输入框!")
                        raise RuntimeError("验证码输入框定位失败")

                    # 检查输入框状态
                    input_diagnosis = self._diagnose_element(captcha_input_selector, "验证码输入框")
                    self._log_diagnosis(input_diagnosis, "验证码输入框(填入前)")

                    # 尝试多种方式填入验证码
                    fill_success = self._fill_with_events(input_locator, ocr_result, captcha_input_selector)
                    # 异步保存验证码图片用于调试（不阻塞登录流程）
                    try:
                        self._save_captcha_image(captcha_bytes, ocr_result)
                    except Exception as save_err:
                        logger.warning(f"[诊断] 保存验证码图片失败：{save_err}")

                    if not fill_success:
                        logger.error("[诊断] 验证码填入失败!")
                        raise RuntimeError("验证码填入失败")

                    # 最终验证
                    final_value = input_locator.input_value()
                    logger.info(f"[诊断] 验证码输入框最终值: '{final_value}'")

                    if final_value != ocr_result:
                        logger.warning(f"[诊断] 警告: 输入值不匹配! 期望 '{ocr_result}', 实际 '{final_value}'")
                else:
                    logger.warning("[诊断] 验证码图片不可见，跳过验证码处理")

            logger.info("=" * 50)

            # Click Login Button
            login_btn_selector = "#loginButton"
            login_btn_diagnosis = self._diagnose_element(login_btn_selector, "登录按钮")
            self._log_diagnosis(login_btn_diagnosis, "登录按钮")

            if not login_btn_diagnosis["found"]:
                raise RuntimeError(f"登录按钮 {login_btn_selector} 未找到!")

            self.page.locator(login_btn_selector).first.click()

            # Check for successful login by waiting for a specific dashboard element or URL change
            logger.info("Waiting for login to complete and dashboard to load...")

            # 检查是否有登录错误提示
            time.sleep(2)  # 等待可能的错误提示
            error_selectors = [
                ".error-message", ".alert-danger", ".login-error",
                "text=验证码错误", "text=用户名或密码错误", "text=登录失败"
            ]
            for err_sel in error_selectors:
                try:
                    if self.page.locator(err_sel).count() > 0:
                        err_text = self.page.locator(err_sel).first.inner_text()
                        logger.error(f"[诊断] 检测到登录错误: {err_text}")
                except:
                    pass

            # Wait until the URL changes from the login URL, or dashboard element appears
            self.page.wait_for_url(f"**{Config.SIPF_DATA_STATUS_URL}**", timeout=15000)
            logger.info("Login successful. Navigated to target platform.")

        except Exception as e:
            logger.error(f"Login failed: {e}")
            # 保存诊断截图
            try:
                timestamp = time.strftime("%Y%m%d-%H%M%S")
                screenshot_path = self.captcha_debug_dir / f"login_failure_{timestamp}.png"
                self.page.screenshot(path=str(screenshot_path), full_page=True)
                logger.info(f"[诊断] 登录失败截图已保存: {screenshot_path}")

                # 保存页面HTML
                html_path = self.captcha_debug_dir / f"login_failure_{timestamp}.html"
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(self.page.content())
                logger.info(f"[诊断] 登录失败HTML已保存: {html_path}")
            except Exception as save_err:
                logger.error(f"[诊断] 保存诊断文件失败: {save_err}")

            raise RuntimeError(f"Failed to authenticate into SIPF system. {e}")