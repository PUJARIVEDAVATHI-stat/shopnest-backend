# Catalog SQL layer. Product tuples are (product_id, product_name, brand, price,
# quantity). Most functions close resources on success only; error cleanup is incomplete.

import logging
from database.db import get_connection
logger = logging.getLogger(__name__)
# Select active categories (ID, name, description), sorted by name. Return
# succeed/data/msg; on error return an empty list and error text. All SQL access starts
# with database.db.get_connection.
def get_categories():
    """
    Fetch all active categories.
    """

    connection = None

    try:
        connection = get_connection()

        cursor = connection.cursor()

        query = """
            SELECT
                category_id,
                category_name,
                description
            FROM shopnest.category
            WHERE is_active = TRUE
            ORDER BY category_name;
        """

        cursor.execute(query)

        rows = cursor.fetchall()

        return {
            "succeed": True,
            "data": rows,
            "msg": ""
        }

    except Exception as error:

        return {
            "succeed": False,
            "data": [],
            "msg": str(error)
        }

    finally:

        if connection:
            connection.close()
            
# Select all product/inventory joined rows ordered by product ID; return succeed/data or
# exception message. No active filter or pagination. All SQL access starts with
# database.db.get_connection.
def get_products():
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
      SELECT
                p.product_id,
                p.product_name,
                p.brand,
                p.price,
                i.quantity
            FROM shopnest.product p
            INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
                ON p.product_id = i.product_id
            ORDER BY p.product_id;
        """)

        data = cursor.fetchall()

        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception as e:
        return {
            "succeed": False,
            "message": str(e)
        }
# Select one product/inventory row by parameterized product ID using fetchone. Missing row
# is returned as successful data=None; resolver handles it. All SQL access starts with
# database.db.get_connection.
def get_product_by_id(product_id):
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                p.product_id,
                p.product_name,
                p.brand,
                p.price,
                i.quantity
            FROM shopnest.product p
            INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
                ON p.product_id = i.product_id
            WHERE p.product_id = %s;
        """, (product_id,))

        data = cursor.fetchone()

        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception as e:
        return {
            "succeed": False,
            "message": str(e)
        }        
# Join product, inventory and subcategory; filter by subcategory.category_id and order by
# product ID. Return matching rows. All SQL access starts with database.db.get_connection.
def get_products_by_category(category_id):
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
    SELECT
        p.product_id,
        p.product_name,
        p.brand,
        p.price,
        i.quantity
    FROM shopnest.product p
    INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
        ON p.product_id = i.product_id
    INNER JOIN shopnest.subcategory s
        ON p.subcategory_id = s.subcategory_id
    WHERE s.category_id = %s
    ORDER BY p.product_id;
""", (category_id,))

        data = cursor.fetchall()

        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception as e:
        return {
            "succeed": False,
            "message": str(e)
        }        

# Join product and inventory; filter product.subcategory_id and order by product ID.
# Return matching rows. All SQL access starts with database.db.get_connection.
def get_products_by_subcategory(subcategory_id):
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                p.product_id,
                p.product_name,
                p.brand,
                p.price,
                i.quantity
            FROM shopnest.product p
            INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
                ON p.product_id = i.product_id
            WHERE p.subcategory_id = %s
            ORDER BY p.product_id;
        """, (subcategory_id,))

        data = cursor.fetchall()

        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception as e:
        return {
            "succeed": False,
            "message": str(e)
        }        
# Use case-insensitive LIKE on product name or brand with percent wildcards around
# keyword; order by name. Return matching rows. All SQL access starts with
# database.db.get_connection.
def search_products(keyword):
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                p.product_id,
                p.product_name,
                p.brand,
                p.price,
                i.quantity
            FROM shopnest.product p
            INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
                ON p.product_id = i.product_id
            WHERE
                LOWER(p.product_name) LIKE LOWER(%s)
                OR LOWER(p.brand) LIKE LOWER(%s)
            ORDER BY p.product_name;
        """, (f"%{keyword}%", f"%{keyword}%"))

        data = cursor.fetchall()

        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception as e:
        return {
            "succeed": False,
            "message": str(e)
        }    
# Map PRICE_ASC, PRICE_DESC, NAME_ASC and NAME_DESC to fixed SQL order clauses; fall back
# to product ID ascending. Return sorted product/inventory rows. All SQL access starts
# with database.db.get_connection.
def get_products_sorted(sort_by):
    try:
        conn = get_connection()
        cursor = conn.cursor()

        order_by = {
            "PRICE_ASC": "p.price ASC",
            "PRICE_DESC": "p.price DESC",
            "NAME_ASC": "p.product_name ASC",
            "NAME_DESC": "p.product_name DESC"
        }.get(sort_by, "p.product_id ASC")

        query = f"""
            SELECT
                p.product_id,
                p.product_name,
                p.brand,
                p.price,
                i.quantity
            FROM shopnest.product p
            INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
                ON p.product_id = i.product_id
            ORDER BY {order_by};
        """

        cursor.execute(query)

        data = cursor.fetchall()

        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception as e:
        return {
            "succeed": False,
            "message": str(e)
        }
    
# Log request parameters; join product, inventory and subcategory. Append optional search,
# category and subcategory filters with bound values. Choose price/name sort from fixed
# clauses, DESC only when requested, otherwise ASC; unknown field defaults to product ID.
# Compute offset=(page-1)*page_size and bind LIMIT/OFFSET. Return rows or log and return
# generic failure. All SQL access starts with database.db.get_connection.
def get_product_listing(
    search,
    category_id,
    subcategory_id,
    sort_by,
    sort_order,
    page,
    page_size
):
    try:
        logger.info(
            "Fetching product listing: search=%s, category_id=%s, "
            "subcategory_id=%s, sort_by=%s, sort_order=%s, "
            "page=%s, page_size=%s",
            search,
            category_id,
            subcategory_id,
            sort_by,
            sort_order,
            page,
            page_size
        )
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.brand,
                p.price,
                i.quantity
            FROM shopnest.product p
            INNER JOIN (
    SELECT
        product_id,
        SUM(quantity) AS quantity
    FROM shopnest.inventory
    GROUP BY product_id
) i
                ON p.product_id = i.product_id
            INNER JOIN shopnest.subcategory s
                ON p.subcategory_id = s.subcategory_id
            WHERE 1 = 1
        """

        params = []

        # Search filter
        if search:
            query += """
                AND (
                    LOWER(p.product_name) LIKE LOWER(%s)
                    OR LOWER(p.brand) LIKE LOWER(%s)
                )
            """
            params.extend([
                f"%{search}%",
                f"%{search}%"
            ])

        # Category filter
        if category_id:
            query += " AND s.category_id = %s"
            params.append(category_id)

        # Subcategory filter
        if subcategory_id:
            query += " AND p.subcategory_id = %s"
            params.append(subcategory_id)

        # Sorting
        direction = "DESC" if sort_order.lower() == "desc" else "ASC"

        if sort_by:
            if sort_by.lower() == "price":
                query += f" ORDER BY p.price {direction}"
            elif sort_by.lower() == "name":
                query += f" ORDER BY p.product_name {direction}"
            else:
                query += " ORDER BY p.product_id"
        else:
            query += " ORDER BY p.product_id"

        # Pagination
        offset = (page - 1) * page_size

        query += """
            LIMIT %s
            OFFSET %s
        """

        params.extend([
            page_size,
            offset
        ])

        cursor.execute(query, tuple(params))

        data = cursor.fetchall()
        logger.info("Product listing fetched successfully: count=%s", len(data))
        cursor.close()
        conn.close()

        return {
            "succeed": True,
            "data": data
        }

    except Exception:
        logger.exception("Failed to fetch product listing")

        return {
            "succeed": False,
            "message": "Unable to fetch products at this time."
        }
        
# ==========================================
# PRODUCT MASTER DATA
# ==========================================

def _fetch_master_data(query):
    """
    Execute a master data SELECT query
    and return the fetched records.
    """

    connection = None

    try:
        connection = get_connection()

        if connection is None:
            raise ConnectionError(
                "Unable to connect to the database."
            )

        with connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()

        return {
            "succeed": True,
            "data": rows,
            "msg": ""
        }

    except Exception:
        logger.exception("Failed to fetch master data")

        return {
            "succeed": False,
            "data": [],
            "msg": "Unable to fetch master data."
        }

    finally:
        if connection is not None:
            connection.close()


def get_all_fabrics():
    """
    Fetch all active fabrics.
    """

    query = """
        SELECT
            fabric_id,
            fabric_name
        FROM shopnest.fabric
        WHERE is_active = TRUE
        ORDER BY fabric_name;
    """

    return _fetch_master_data(query)


def get_all_designs():
    """
    Fetch all active designs.
    """

    query = """
        SELECT
            design_id,
            design_name
        FROM shopnest.design
        WHERE is_active = TRUE
        ORDER BY design_name;
    """

    return _fetch_master_data(query)


def get_all_colours():
    """
    Fetch all active colours.
    """

    query = """
        SELECT
            colour_id,
            colour_name,
            hex_code
        FROM shopnest.colour
        WHERE is_active = TRUE
        ORDER BY colour_name;
    """

    return _fetch_master_data(query)  


# ==========================================
# CREATE PRODUCT WITH COLOUR VARIANTS
# ==========================================

def create_product(
    subcategory_id,
    product_name,
    fabric_id,
    design_id,
    price,
    description,
    variants
):
    connection = None

    try:
        connection = get_connection()

        if connection is None:
            raise ConnectionError(
                "Unable to connect to the database."
            )

        connection.autocommit = False

        with connection.cursor() as cursor:
            
            # Validate active subcategory
            cursor.execute("""
                SELECT subcategory_id
                FROM shopnest.subcategory
                WHERE subcategory_id = %s
                AND is_active = TRUE
                FOR SHARE;
            """, (subcategory_id,))

            if cursor.fetchone() is None:
                connection.rollback()
                return {
                    "succeed": False,
                    "data": None,
                    "msg": "Invalid or inactive subcategory."
                }

            # Validate active fabric
            cursor.execute("""
                SELECT fabric_id
                FROM shopnest.fabric
                WHERE fabric_id = %s
                AND is_active = TRUE
                FOR SHARE;
            """, (fabric_id,))

            if cursor.fetchone() is None:
                connection.rollback()
                return {
                    "succeed": False,
                    "data": None,
                    "msg": "Invalid or inactive fabric."
                }

            # Validate active design
            cursor.execute("""
                SELECT design_id
                FROM shopnest.design
                WHERE design_id = %s
                AND is_active = TRUE
                FOR SHARE;
            """, (design_id,))

            if cursor.fetchone() is None:
                connection.rollback()
                return {
                    "succeed": False,
                    "data": None,
                    "msg": "Invalid or inactive design."
                }

            # Validate all selected colours
            colour_ids = sorted({
                variant["colour_id"]
                for variant in variants
            })

            cursor.execute("""
                SELECT colour_id
                FROM shopnest.colour
                WHERE colour_id = ANY(%s)
                AND is_active = TRUE
                ORDER BY colour_id
                FOR SHARE;
            """, (colour_ids,))

            active_colour_ids = {
                row[0] for row in cursor.fetchall()
            }

            if set(colour_ids) != active_colour_ids:
                connection.rollback()
                return {
                    "succeed": False,
                    "data": None,
                    "msg": "One or more colours are invalid or inactive."
                }

            # Step 1: Insert the main product
            cursor.execute("""
                INSERT INTO shopnest.product (
                    subcategory_id,
                    product_name,
                    fabric_id,
                    design_id,
                    price,
                    description
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING product_id;
            """, (
                subcategory_id,
                product_name,
                fabric_id,
                design_id,
                price,
                description
            ))

            product_id = cursor.fetchone()[0]

            # Step 2: Insert each colour variant
            for index, variant in enumerate(variants):

                cursor.execute("""
                    INSERT INTO shopnest.product_variant (
                        product_id,
                        colour_id
                    )
                    VALUES (%s, %s)
                    RETURNING variant_id;
                """, (
                    product_id,
                    variant["colour_id"]
                ))

                variant_id = cursor.fetchone()[0]

                # Step 3: Insert variant image
                cursor.execute("""
                    INSERT INTO shopnest.product_image (
                        product_id,
                        variant_id,
                        image_url,
                        is_primary,
                        display_order
                    )
                    VALUES (%s, %s, %s, %s, %s);
                """, (
                    product_id,
                    variant_id,
                    variant["image_url"],
                    index == 0,
                    index + 1
                ))

                # Step 4: Insert variant inventory
                cursor.execute("""
                    INSERT INTO shopnest.inventory (
                        product_id,
                        variant_id,
                        quantity
                    )
                    VALUES (%s, %s, %s);
                """, (
                    product_id,
                    variant_id,
                    variant["quantity"]
                ))

        # Step 5: Commit all database operations
        connection.commit()

        return {
            "succeed": True,
            "data": {
                "product_id": product_id
            },
            "msg": "Product created successfully."
        }

    except Exception:

        # Undo all inserts if any operation fails
        if connection is not None:
            connection.rollback()

        logger.exception("Failed to create product")

        return {
            "succeed": False,
            "data": None,
            "msg": "Unable to create product."
        }

    finally:

        if connection is not None:
            connection.close()      