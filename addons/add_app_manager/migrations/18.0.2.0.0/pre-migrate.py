
def migrate(cr, version):
    """
    Migration script khi upgrade module lên version multi-company.

    - Tạo relation table mới
    - Migrate dữ liệu hiện tại
    """

    # 1. Tạo bảng relation (nếu chưa có)
    cr.execute("""
        CREATE TABLE IF NOT EXISTS add_customize_company_rel (
            layout_id INTEGER NOT NULL REFERENCES add_customize(id) ON DELETE CASCADE,
            company_id INTEGER NOT NULL REFERENCES res_company(id) ON DELETE CASCADE,
            PRIMARY KEY (layout_id, company_id)
        )
    """)

    # 2. Migrate existing active layout
    # Gán layout đang active cho TẤT CẢ companies (backward compatibility)
    cr.execute("""
        INSERT INTO add_customize_company_rel (layout_id, company_id)
        SELECT ac.id, rc.id
        FROM add_customize ac
        CROSS JOIN res_company rc
        WHERE ac.is_active = TRUE
        ON CONFLICT DO NOTHING
    """)

    print("✅ Migrated add_customize to multi-company structure")