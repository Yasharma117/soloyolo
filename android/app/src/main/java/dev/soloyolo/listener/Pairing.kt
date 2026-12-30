package dev.soloyolo.listener

import android.os.Build
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Pairing with the Mac: trade the one-time code its Set up screen (or `python -m spike phone`) shows for a
 *  device token, the same way the phone app does (POST /api/phone/pair, docs/PHONE.md). The token is kept in
 *  the app's private settings and sent as a bearer token with each upload. */
object Pairing {
    private val CODE = Regex("^[A-Za-z0-9]{4}-?[A-Za-z0-9]{4}$")

    fun isCode(text: String): Boolean = CODE.matches(text.trim())

    fun pair(url: String, code: String, done: (Result<String>) -> Unit) {
        Thread {
            done(runCatching {
                require(url.isNotEmpty()) { "type the Mac's address first" }
                val c = URL("$url/api/phone/pair").openConnection() as HttpURLConnection
                try {
                    c.requestMethod = "POST"
                    c.connectTimeout = 10_000
                    c.readTimeout = 20_000
                    c.doOutput = true
                    c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    val body = JSONObject().put("code", code.trim()).put("name", "Listener on ${Build.MODEL}").toString()
                    c.outputStream.use { it.write(body.toByteArray()) }
                    val ok = c.responseCode in 200..299
                    val text = (if (ok) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
                    if (!ok) error(text.ifBlank { "the Mac answered ${c.responseCode}" })
                    JSONObject(text).getString("token")
                } finally {
                    c.disconnect()
                }
            })
        }.start()
    }
}
