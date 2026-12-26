"""Site giả để diễn tập cập nhật danh mục, không đo thứ hạng tìm kiếm."""

from html import escape


class Site:
    def __init__(self, data):
        self.data = data
        self.cache = {}

    def build(self):
        self.cache = {locale: self.render(locale) for locale in self.data["locales"]}

    def render(self, locale):
        value = self.data
        links = "".join(
            f'<link rel="alternate" hreflang="{escape(lang)}" href="{escape(url)}">'
            for lang, url in value["locales"].items()
        )
        return (
            f'<html lang="{escape(locale)}"><head>{links}</head><body>'
            f'<span id="name">{escape(value["name"])}</span>'
            f'<span id="address">{escape(value["address"])}</span>'
            f'<span id="hours">{escape(value["hours"])}</span>'
            f'<span id="variant">{escape(value["variant"])}</span>'
            f'<span id="price">{value["price"]}</span><span id="stock">{value["stock"]}</span>'
            f'<img src="{escape(value["image"])}" alt="{escape(value["alt"])}">'
            f'<a id="filter" href="{escape(value["filter"])}">lọc</a>'
            f'<a id="video" href="{escape(value["video"])}">'
            f'<img src="{escape(value["thumbnail"])}" alt="video"></a></body></html>'
        )
