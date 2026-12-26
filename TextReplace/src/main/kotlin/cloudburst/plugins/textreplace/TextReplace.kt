// Attribution Notice: Nyx modified Cloudburst’s TextReplace outgoing hook. OSL 3.0.
package cloudburst.plugins.textreplace

import android.graphics.drawable.Drawable
import androidx.core.content.ContextCompat
import com.aliucord.annotations.AliucordPlugin
import com.aliucord.entities.Plugin
import com.aliucord.patcher.Hook
import com.aliucord.patcher.PreHook
import com.aliucord.patcher.Patcher
import com.aliucord.Utils
import android.content.Context
import android.widget.FrameLayout
import com.aliucord.utils.ReflectUtils
import com.aliucord.api.SettingsAPI
import com.discord.stores.StoreStream
import com.discord.api.premium.PremiumTier

import cloudburst.plugins.textreplace.utils.TextReplacement
import cloudburst.plugins.textreplace.ui.ReplacerSettings

@AliucordPlugin
class TextReplace : Plugin() {
    lateinit var pluginIcon: Drawable
    init {
        settingsTab = SettingsTab(ReplacerSettings::class.java)
    }

    override fun load(context: Context) {
        pluginIcon = ContextCompat.getDrawable(context, Utils.getResId("drawable_icon_sync_integration", "drawable"))!!
    }

    override fun start(context: Context) {
        mSettings = settings
        TextReplace.replacementRules = settings.getObject(
            "TextReplace_Rules", 
            TextReplacement.DEFAULT_LIST, 
            Array<TextReplacement>::class.java
        )

        with(com.discord.api.message.Message::class.java) {
            patcher.patch(getDeclaredMethod("i"), Hook { callFrame -> try {
                if (callFrame.result == null) return@Hook
                var content = callFrame.result as String
                if (content == "") return@Hook
                for (rule in TextReplace.replacementRules) {
                    if (!rule.matchSent) continue
                    if (rule.matches(content)) {
                        content = rule.replace(content)
                    }
                }
                callFrame.result = content
            } catch (ignored: Throwable) {
                logger.error(ignored)
            }})
        }

        // Replace once at the common outgoing boundary, after input plugins run.
        with(com.discord.stores.StoreMessages::class.java) {
            patcher.patch(getDeclaredMethod(
                "sendMessage", Long::class.javaPrimitiveType, com.discord.models.user.User::class.java,
                String::class.java, List::class.java, List::class.java, List::class.java,
                com.discord.api.message.MessageReference::class.java,
                com.discord.api.message.allowedmentions.MessageAllowedMentions::class.java,
                com.discord.api.application.Application::class.java, com.discord.api.activity.Activity::class.java,
                com.discord.api.message.activity.MessageActivity::class.java,
                Long::class.javaObjectType, Long::class.javaObjectType, Int::class.javaObjectType,
                com.discord.utilities.captcha.CaptchaHelper.CaptchaPayload::class.java
            ), PreHook { callFrame -> try {
                // A resend already contains the transformed text.
                if (callFrame.args[13] != null) return@PreHook
                var content = callFrame.args[2] as String? ?: ""
                if (content == "") return@PreHook
                for (rule in TextReplace.replacementRules) {
                    if (!rule.matchUnsent) continue
                    if (rule.matches(content)) {
                        content = rule.replace(content)
                    }
                }
                callFrame.args[2] = content
                return@PreHook
            } catch (ignored: Throwable) {
                logger.error(ignored)
            }})
        }

        with(com.discord.api.message.embed.MessageEmbed::class.java) {
            patcher.patch(getDeclaredMethod("j"), Hook { callFrame -> try {
                if (callFrame.result == null) return@Hook
                var content = callFrame.result as String
                if (content == "") return@Hook
                for (rule in TextReplace.replacementRules) {
                    if (!rule.matchEmbeds) continue
                    if (rule.matches(content)) {
                        content = rule.replace(content)
                    }
                }
                callFrame.result = content
            } catch (ignored: Throwable) {
                logger.error(ignored)
            }})

            patcher.patch(getDeclaredMethod("c"), Hook { callFrame -> try {
                if (callFrame.result == null) return@Hook
                var content = callFrame.result as String
                if (content == "") return@Hook
                for (rule in TextReplace.replacementRules) {
                    if (!rule.matchEmbeds) continue
                    if (rule.matches(content)) {
                        content = rule.replace(content)
                    }
                }
                callFrame.result = content
            } catch (ignored: Throwable) {
                logger.error(ignored)
            }})
        }
    }

    override fun stop(context: Context) = patcher.unpatchAll()

    companion object {
        lateinit var mSettings: SettingsAPI
        var replacementRules = TextReplacement.DEFAULT_LIST
    }
}
