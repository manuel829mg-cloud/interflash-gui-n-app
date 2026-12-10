package tv.own.owntv.features.live

import java.text.Normalizer
import java.util.Locale

internal object CountryFolderFlags {
    private val accents = Regex("\\p{M}+")
    private val separators = Regex("\\s*[|:/·—–-]+\\s*")
    private val words = Regex("[^a-z0-9]+")
    private val flagRange = 0x1F1E6..0x1F1FF

    private fun normalize(text: String): String =
        Normalizer.normalize(text, Normalizer.Form.NFD)
            .replace(accents, "")
            .lowercase(Locale.ROOT)
            .replace(words, " ")
            .trim()

    private val names = buildMap {
        val languages = listOf(Locale.forLanguageTag("es"), Locale.ENGLISH, Locale.forLanguageTag("pt"))
        for (code in Locale.getISOCountries()) {
            val country = Locale("", code)
            for (locale in languages) put(normalize(country.getDisplayCountry(locale)), code)
        }
        put("dominicana", "DO")
        put("dominicano", "DO")
        put("dominicanos", "DO")
        put("canales dominicanos en vivo", "DO")
        put("vivord", "DO")
        put("usa", "US")
        put("ee uu", "US")
        put("uk", "GB")
        put("inglaterra", "GB")
        put("brasil", "BR")
    }

    private fun existingFlag(value: String): Boolean =
        value.codePoints().toArray().asSequence().zipWithNext().any { (a, b) ->
            a in flagRange && b in flagRange
        }

    private fun countryCode(value: String): String? {
        names[normalize(value)]?.let { return it }
        for (part in value.split(separators)) {
            names[normalize(part)]?.let { return it }
            if (part.length == 2 && part in Locale.getISOCountries() && part != "TV" && part != "HD" && part != "SD") {
                return part
            }
        }
        return null
    }

    fun label(title: String, providerCategory: String?): String {
        if (existingFlag(title)) return title
        val code = providerCategory?.let(::countryCode) ?: countryCode(title) ?: return title
        val flag = StringBuilder().apply {
            for (letter in code) appendCodePoint(0x1F1E6 + (letter - 'A'))
        }
        return "$flag $title"
    }
}
