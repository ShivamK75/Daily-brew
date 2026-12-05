"""Café menu shown on /menu: 14 coffee drinks. Plain data; the page searches it in the browser.

size:     serving size (ml) for drinks, weight (g) for food
diet:     "veg" | "vegan" | "nonveg"
caffeine: True if the item contains coffee, tea or chocolate caffeine
img:      photo under static/img/. Photos in img/menu/photos/ are public domain (CC0 / PDM, from
          Openverse), so they need no credit. Only swap in photos with the same licence.
          The cold brew and iced latte use Daily Brew's own product photos.
"""
CATEGORIES = [
    {"id": "hot",     "name": "Hot coffee",    "blurb": "Pulled to order from our medium-roast Chikmagalur arabica."},
    {"id": "iced",    "name": "Cold & iced",   "blurb": "Cold brew steeped for up to 16 hours, and coffee over ice."},
]


def _item(cat, name, price, size, desc, details, photo, diet="veg", caffeine=True, tags=()):
    return {"cat": cat, "name": name, "price": price, "size": size, "desc": desc, "details": details,
            "photo": photo, "diet": diet, "caffeine": caffeine, "tags": list(tags)}


MENU = [
    # hot coffee
    _item("hot", "Espresso", 140, "60 ml", "A double shot with a thick hazelnut crema.",
          "Two shots of our medium-roast arabica, pulled for 28 seconds. Notes of dark chocolate and roasted hazelnut, with a thick golden crema. Served with a glass of water.",
          "espresso", "vegan"),
    _item("hot", "Americano", 160, "240 ml", "A double shot lengthened with hot water.",
          "Two shots of our medium-roast arabica topped up with hot water. The same chocolate-and-hazelnut notes as the espresso, in a longer, gentler cup. Milk on the side if you like.",
          "americano", "vegan"),
    _item("hot", "Macchiato", 160, "90 ml", "Espresso 'stained' with a spoon of milk foam.",
          "A double espresso marked with a small spoonful of steamed milk foam. Strong like an espresso, with the edges softened.",
          "macchiato"),
    _item("hot", "Cappuccino", 210, "240 ml", "Equal parts espresso, steamed milk and velvety foam.",
          "A double shot topped with steamed milk and a deep layer of velvety microfoam, finished with latte art. Ask for oat milk at no extra cost.",
          "cappuccino", tags=["popular"]),
    _item("hot", "Flat White", 230, "180 ml", "A double ristretto with thin, silky microfoam.",
          "A double ristretto (a shorter, sweeter shot) with a thin layer of velvety microfoam. Stronger coffee taste than a latte, in a smaller cup.",
          "flat-white", tags=["new"]),
    _item("hot", "Café Latte", 220, "300 ml", "Espresso with plenty of silky steamed milk.",
          "A double shot of espresso with silky steamed milk and a thin layer of foam. Milder and creamier than a cappuccino. Add hazelnut or vanilla syrup for ₹30.",
          "latte"),
    _item("hot", "Mocha", 250, "300 ml", "Espresso, dark chocolate and steamed milk.",
          "Espresso stirred into melted 55% dark chocolate and steamed milk, topped with whipped cream and a chocolate drizzle.",
          "mocha"),
    _item("hot", "Filter Kaapi", 150, "150 ml", "South Indian decoction with frothy milk.",
          "Strong coffee-chicory decoction brewed in a brass filter, mixed with hot milk and a little sugar, then poured back and forth until frothy. Served in a dabarah.",
          "kaapi", tags=["popular"]),
    # cold & iced
    _item("iced", "Classic Cold Brew", 220, "350 ml", "Our 16-hour cold brew over ice.",
          "Coarse-ground arabica steeped in cold water for up to 16 hours, then filtered. Smooth, bold and never bitter. About 150 mg caffeine. Add milk or cream on request.",
          "products/classic-cold-brew.jpg", "vegan", tags=["popular"]),
    _item("iced", "Iced Americano", 190, "350 ml", "Espresso and cold water over ice.",
          "A double shot of espresso poured over ice and topped with chilled water. Clean, bright and refreshing. Ask for a splash of milk or a pump of syrup.",
          "iced-americano", "vegan"),
    _item("iced", "Iced Latte", 230, "350 ml", "Espresso and cold milk over ice.",
          "A double shot of espresso poured over ice and topped with cold milk. Ask for it with oat milk or a pump of hazelnut syrup.",
          "products/hazelnut-cold-brew.jpg"),
    _item("iced", "Vietnamese Iced Coffee", 240, "250 ml", "Slow-dripped through a phin, with condensed milk.",
          "Dark-roast coffee dripped slowly through a traditional phin filter onto sweetened condensed milk, then stirred and poured over ice. Rich, sweet and strong.",
          "vietnamese-iced", tags=["new"]),
    _item("iced", "Caramel Frappé", 280, "400 ml", "Blended coffee, caramel and ice, with whipped cream.",
          "Espresso blended with milk, ice and house caramel sauce until thick, then topped with whipped cream and a caramel drizzle.",
          "caramel-frappe", tags=["new"]),
    _item("iced", "Affogato", 220, "120 g", "A scoop of vanilla ice cream drowned in hot espresso.",
          "A scoop of vanilla bean gelato with a double shot of hot espresso poured over it at the table. Half dessert, half coffee.",
          "affogato"),
]

for _m in MENU:
    _m["id"] = "menu-" + "".join(c if c.isalnum() else "-" for c in _m["name"].lower()).strip("-")
    # "products/..." = Daily Brew's own product photo; otherwise a public-domain photo in img/menu/photos/
    _m["img"] = "img/" + _m["photo"] if "/" in _m["photo"] else f"img/menu/photos/{_m['photo']}.jpg"
