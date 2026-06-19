from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger, AstrBotConfig


@register(
    "astrbot_plugin_manager",
    "小红蛋",
    "在聊天中管理 AstrBot 插件：查看列表、启停、重载、安装、卸载、更新",
    "0.1.0",
    "https://github.com/NekoAiDev/astrbot-plugin-manager",
)
class PluginManager(Star):
    """插件管理助手 - 通过聊天指令管理 AstrBot 插件"""

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config

    # ─────────────────────────────────────────
    # 工具方法
    # ─────────────────────────────────────────

    def _get_pm(self):
        """获取 PluginManager 实例"""
        pm = self.context._star_manager
        if pm is None:
            raise RuntimeError("PluginManager 未初始化，无法执行操作")
        return pm

    def _format_star(self, star) -> str:
        """格式化单个插件信息"""
        status = "✅ 启用" if star.activated else "❌ 禁用"
        reserved = " 🔒保留" if getattr(star, "reserved", False) else ""
        version = f" v{star.version}" if getattr(star, "version", None) else ""
        author = f" · {star.author}" if getattr(star, "author", None) else ""
        return f"{status}{reserved}  {star.name}{version}{author}"

    # ─────────────────────────────────────────
    # /plugin list
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin list")
    async def list_plugins(self, event: AstrMessageEvent):
        """查看所有已加载的插件"""
        stars = self.context.get_all_stars()
        if not stars:
            yield event.plain_result("📦 当前没有加载任何插件。")
            return

        activated = [s for s in stars if s.activated and not getattr(s, "reserved", False)]
        deactivated = [s for s in stars if not s.activated and not getattr(s, "reserved", False)]
        reserved = [s for s in stars if getattr(s, "reserved", False)]

        lines = ["📦 **插件列表**", f"共 {len(stars)} 个插件"]
        if activated:
            lines.append(f"\n**✅ 已启用 ({len(activated)})**")
            for s in activated:
                version = f" v{s.version}" if getattr(s, "version", None) else ""
                lines.append(f"  · {s.name}{version}")
        if deactivated:
            lines.append(f"\n**❌ 已禁用 ({len(deactivated)})**")
            for s in deactivated:
                version = f" v{s.version}" if getattr(s, "version", None) else ""
                lines.append(f"  · {s.name}{version}")
        if reserved:
            lines.append(f"\n**🔒 保留插件 ({len(reserved)})**")
            for s in reserved:
                version = f" v{s.version}" if getattr(s, "version", None) else ""
                lines.append(f"  · {s.name}{version}")

        yield event.plain_result("\n".join(lines))

    # ─────────────────────────────────────────
    # /plugin info
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin info")
    async def plugin_info(self, event: AstrMessageEvent, name: str):
        """查看插件详情  用法：/plugin info <插件名>"""
        star = self.context.get_registered_star(name)
        if not star:
            yield event.plain_result(f"❌ 找不到插件「{name}」")
            return

        lines = [
            f"📋 **插件详情：{star.name}**",
            f"显示名：{getattr(star, 'display_name', name)}",
            f"状态：{'✅ 启用' if star.activated else '❌ 禁用'}",
        ]
        if getattr(star, "version", None):
            lines.append(f"版本：{star.version}")
        if getattr(star, "author", None):
            lines.append(f"作者：{star.author}")
        if getattr(star, "repo", None):
            lines.append(f"仓库：{star.repo}")
        if getattr(star, "description", None):
            lines.append(f"描述：{star.description}")
        if getattr(star, "root_dir_name", None):
            lines.append(f"目录：{star.root_dir_name}")
        if getattr(star, "reserved", False):
            lines.append("类型：🔒 保留插件（不可卸载）")

        yield event.plain_result("\n".join(lines))

    # ─────────────────────────────────────────
    # /plugin disable
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin disable")
    async def disable_plugin(self, event: AstrMessageEvent, name: str):
        """禁用插件  用法：/plugin disable <插件名>"""
        star = self.context.get_registered_star(name)
        if not star:
            yield event.plain_result(f"❌ 找不到插件「{name}」")
            return
        if not star.activated:
            yield event.plain_result(f"⚠️ 插件「{name}」已经是禁用状态")
            return
        if getattr(star, "reserved", False):
            yield event.plain_result(f"❌ 「{name}」是保留插件，无法禁用")
            return

        try:
            pm = self._get_pm()
            await pm.turn_off_plugin(name)
            yield event.plain_result(f"✅ 已禁用插件「{name}」")
        except Exception as e:
            logger.error(f"[插件管理] 禁用失败: {e}")
            yield event.plain_result(f"❌ 禁用失败：{e}")

    # ─────────────────────────────────────────
    # /plugin enable
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin enable")
    async def enable_plugin(self, event: AstrMessageEvent, name: str):
        """启用插件  用法：/plugin enable <插件名>"""
        star = self.context.get_registered_star(name)
        if star and star.activated:
            yield event.plain_result(f"⚠️ 插件「{name}」已经是启用状态")
            return
        if star and getattr(star, "reserved", False):
            yield event.plain_result(f"❌ 「{name}」是保留插件，无需手动启用")
            return

        try:
            pm = self._get_pm()
            await pm.turn_on_plugin(name)
            yield event.plain_result(f"✅ 已启用插件「{name}」")
        except Exception as e:
            logger.error(f"[插件管理] 启用失败: {e}")
            yield event.plain_result(f"❌ 启用失败：{e}")

    # ─────────────────────────────────────────
    # /plugin reload
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin reload")
    async def reload_plugin(self, event: AstrMessageEvent, name: str):
        """重载插件  用法：/plugin reload <插件名>"""
        star = self.context.get_registered_star(name)
        if not star:
            yield event.plain_result(f"❌ 找不到插件「{name}」")
            return

        try:
            pm = self._get_pm()
            await pm.reload(name)
            yield event.plain_result(f"✅ 已重载插件「{name}」")
        except Exception as e:
            logger.error(f"[插件管理] 重载失败: {e}")
            yield event.plain_result(f"❌ 重载失败：{e}")

    # ─────────────────────────────────────────
    # /plugin install
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin install")
    async def install_plugin(self, event: AstrMessageEvent, repo_url: str):
        """从 GitHub 仓库安装插件  用法：/plugin install <仓库URL>"""
        if not self.config.get("allow_install", False):
            yield event.plain_result(
                "❌ 安装功能未开启。\n"
                "请在 AstrBot 插件配置中开启 allow_install 选项，或在配置文件中设置。"
            )
            return

        yield event.plain_result(f"⏳ 正在从 {repo_url} 安装插件，请稍候...")

        try:
            pm = self._get_pm()
            result = await pm.install_plugin(repo_url)
            if result:
                plugin_name = result.get("name", "未知")
                yield event.plain_result(f"✅ 插件安装成功！「{plugin_name}」")
            else:
                yield event.plain_result("✅ 插件安装完成（无法获取详细信息）")
        except Exception as e:
            logger.error(f"[插件管理] 安装失败: {e}")
            yield event.plain_result(f"❌ 安装失败：{e}")

    # ─────────────────────────────────────────
    # /plugin uninstall
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin uninstall")
    async def uninstall_plugin(self, event: AstrMessageEvent, name: str):
        """卸载插件  用法：/plugin uninstall <插件名>"""

        # 防止卸载自己
        if name == "astrbot_plugin_manager":
            yield event.plain_result("❌ 不能卸载插件管理助手本身（需要先手动禁用本插件）")
            return

        if not self.config.get("allow_uninstall", False):
            yield event.plain_result(
                "❌ 卸载功能未开启。\n"
                "请在 AstrBot 插件配置中开启 allow_uninstall 选项，或在配置文件中设置。"
            )
            return

        star = self.context.get_registered_star(name)
        if not star:
            yield event.plain_result(f"❌ 找不到插件「{name}」")
            return
        if getattr(star, "reserved", False):
            yield event.plain_result(f"❌ 「{name}」是保留插件，无法卸载")
            return

        try:
            pm = self._get_pm()
            await pm.uninstall_plugin(name, delete_config=False, delete_data=False)
            yield event.plain_result(f"✅ 已卸载插件「{name}」")
        except Exception as e:
            logger.error(f"[插件管理] 卸载失败: {e}")
            yield event.plain_result(f"❌ 卸载失败：{e}")

    # ─────────────────────────────────────────
    # /plugin update
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin update")
    async def update_plugin(self, event: AstrMessageEvent, name: str):
        """更新插件（从原仓库拉取最新版本）  用法：/plugin update <插件名>"""
        star = self.context.get_registered_star(name)
        if not star:
            yield event.plain_result(f"❌ 找不到插件「{name}」")
            return
        if getattr(star, "reserved", False):
            yield event.plain_result(f"❌ 「{name}」是保留插件，无法更新")
            return
        if not getattr(star, "repo", None):
            yield event.plain_result(f"❌ 插件「{name}」没有配置仓库地址，无法自动更新")
            return

        yield event.plain_result(f"⏳ 正在更新插件「{name}」，请稍候...")

        try:
            pm = self._get_pm()
            await pm.update_plugin(name)
            yield event.plain_result(f"✅ 插件「{name}」更新完成，已自动重载")
        except Exception as e:
            logger.error(f"[插件管理] 更新失败: {e}")
            yield event.plain_result(f"❌ 更新失败：{e}")

    # ─────────────────────────────────────────
    # /plugin help
    # ─────────────────────────────────────────

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("plugin help")
    async def plugin_help(self, event: AstrMessageEvent):
        """查看插件管理助手帮助"""
        lines = [
            "🛠️ **插件管理助手 帮助**",
            "",
            "**查看**",
            "  /plugin list — 查看所有插件",
            "  /plugin info <名称> — 查看插件详情",
            "",
            "**启停**",
            "  /plugin enable <名称> — 启用插件",
            "  /plugin disable <名称> — 禁用插件",
            "  /plugin reload <名称> — 重载插件",
            "",
            "**安装/卸载**",
            "  /plugin install <GitHub URL> — 安装插件（需开启 allow_install）",
            "  /plugin uninstall <名称> — 卸载插件（需开启 allow_uninstall）",
            "  /plugin update <名称> — 更新插件",
            "",
            "**其他**",
            "  /plugin help — 显示本帮助",
            "",
            "💡 所有指令需要管理员权限",
        ]
        yield event.plain_result("\n".join(lines))

    async def terminate(self):
        logger.info("[插件管理助手] 插件已卸载")
