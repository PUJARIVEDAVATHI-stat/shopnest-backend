# Database integration tests calling product repository directly. Require existing schema
# and seeded catalog data.

from repositories.product_repository import (
    get_product_listing,
    get_product_by_id,
    search_products,
    get_products_by_category,
    get_products_by_subcategory
)


# Call get_product_listing with no filters, page 1 size 10 and assert success and nonempty
# rows.
def test_get_product_listing():
    result = get_product_listing(
        None,
        None,
        None,
        None,
        "asc",
        1,
        10
    )

    assert result["succeed"] is True
    assert len(result["data"]) > 0


# Search saree and assert success and at least two matching rows.
def test_search_products():
    result = search_products("saree")

    assert result["succeed"] is True
    assert len(result["data"]) >= 2


# Fetch ID 1 and assert it is Silk Saree; depends on specific seed data.
def test_get_product_by_id():
    result = get_product_by_id(1)

    assert result["succeed"] is True
    assert result["data"][0] == 1
    assert result["data"][1] == "Silk Saree"


# Fetch category 1 and assert success and nonempty rows.
def test_products_by_category():
    result = get_products_by_category(1)

    assert result["succeed"] is True
    assert len(result["data"]) > 0


# Fetch subcategory 1 and assert success and nonempty rows.
def test_products_by_subcategory():
    result = get_products_by_subcategory(1)

    assert result["succeed"] is True
    assert len(result["data"]) > 0


# Request price ascending and compare extracted row[3] prices with sorted prices.
def test_product_listing_price_ascending():
    result = get_product_listing(
        None,
        None,
        None,
        "price",
        "asc",
        1,
        10
    )

    assert result["succeed"] is True

    prices = [row[3] for row in result["data"]]

    assert prices == sorted(prices)


# Request price descending and compare extracted prices with reverse-sorted prices.
def test_product_listing_price_descending():
    result = get_product_listing(
        None,
        None,
        None,
        "price",
        "desc",
        1,
        10
    )

    assert result["succeed"] is True

    prices = [row[3] for row in result["data"]]

    assert prices == sorted(prices, reverse=True)


# Request page 1 size 2 and assert success and no more than two rows.
def test_product_listing_pagination():
    result = get_product_listing(
        None,
        None,
        None,
        None,
        "asc",
        1,
        2
    )

    assert result["succeed"] is True
    assert len(result["data"]) <= 2