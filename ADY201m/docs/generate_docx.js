const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, AlignmentType, PageBreak } = require("docx");
const fs = require("fs");

// Helper: Tạo Heading
const createHeading = (text, level) => {
    return new Paragraph({
        children: [
            new TextRun({ 
                text: text, 
                font: "Times New Roman", 
                size: level === 1 ? 32 : level === 2 ? 28 : 24, 
                bold: true, 
                color: level === 1 ? "1F497D" : "2F5496" 
            })
        ],
        spacing: { before: 240, after: 120 },
        keepWithNext: true
    });
};

// Helper: Tạo Paragraph đơn giản
const createParagraph = (text, options = {}) => {
    return new Paragraph({
        children: [new TextRun({ text: text, font: "Times New Roman", size: 24, ...options })],
        spacing: { before: 100, after: 100, line: 360 }
    });
};

// Helper: Tạo Paragraph có định dạng in đậm tiền tố (Runs)
const createParagraphRuns = (runs, spacing = { before: 100, after: 100, line: 360 }) => {
    return new Paragraph({
        children: runs.map(run => new TextRun({ font: "Times New Roman", size: 24, ...run })),
        spacing: spacing
    });
};

// Helper: Tạo Bullet point
const createBullet = (text, options = {}) => {
    return new Paragraph({
        children: [new TextRun({ text: text, font: "Times New Roman", size: 24, ...options })],
        bullet: { level: 0 },
        spacing: { before: 60, after: 60, line: 300 }
    });
};

// Helper: Tạo Cell cho Table
const createTableCell = (text, widthPct, bold = false, align = AlignmentType.CENTER) => {
    return new TableCell({
        children: [
            new Paragraph({
                children: [new TextRun({ text: text, font: "Times New Roman", size: 22, bold: bold })],
                alignment: align,
                spacing: { before: 80, after: 80 }
            })
        ],
        width: { size: widthPct, type: WidthType.PERCENTAGE }
    });
};

// Helper: Tạo Row cho Table
const createTableRow = (cellsData, widths, bold = false, align = AlignmentType.CENTER) => {
    return new TableRow({
        children: cellsData.map((text, idx) => createTableCell(text, widths[idx], bold, align))
    });
};

// Helper: Tạo Table hoàn chỉnh
const createTable = (headers, rowsData, widths, align = AlignmentType.CENTER) => {
    return new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        rows: [
            createTableRow(headers, widths, true, align),
            ...rowsData.map(rowData => createTableRow(rowData, widths, false, align))
        ],
        spacing: { before: 150, after: 150 }
    });
};

// ── XÂY DỰNG NỘI DUNG ──────────────────────────────────────────────────────────
const children = [];

// 1. Trang bìa (Cover Page)
children.push(
    new Paragraph({
        children: [new TextRun({ text: "BÁO CÁO ĐỒ ÁN MÔN HỌC", font: "Times New Roman", size: 48, bold: true, color: "1F497D" })],
        alignment: AlignmentType.CENTER,
        spacing: { before: 1500, after: 200 }
    }),
    new Paragraph({
        children: [new TextRun({ text: "Olist E-Commerce Analytics", font: "Times New Roman", size: 36, bold: true, color: "595959" })],
        alignment: AlignmentType.CENTER,
        spacing: { before: 200, after: 600 }
    }),
    new Paragraph({
        children: [new TextRun({ text: "Hệ thống Phân tích Dữ liệu và Phân khúc Khách hàng Toàn diện", font: "Times New Roman", size: 26, italic: true })],
        alignment: AlignmentType.CENTER,
        spacing: { before: 200, after: 1200 }
    }),
    new Paragraph({
        children: [
            new TextRun({ text: "Môn học: ADY201m  |  Lớp: AI2012\n", font: "Times New Roman", size: 24, bold: true }),
            new TextRun({ text: "Cơ sở dữ liệu: SQL Server\n", font: "Times New Roman", size: 24 }),
            new TextRun({ text: "Ngày thực hiện: 06/06/2026", font: "Times New Roman", size: 24 })
        ],
        alignment: AlignmentType.CENTER,
        spacing: { before: 1000, after: 1200 }
    }),
    new Paragraph({ children: [new PageBreak()] })
);

// 2. Mục lục (Table of Contents)
children.push(
    createHeading("MỤC LỤC BÁO CÁO", 1),
    createParagraph("I. HIỂU VẤN ĐỀ VÀ PHƯƠNG PHÁP PHÂN TÍCH ........................................................................ 3", { bold: true }),
    createParagraph("   1. Phát biểu bài toán ............................................................................................................................ 3"),
    createParagraph("   2. Mục tiêu dự án .............................................................................................................................. 3"),
    createParagraph("   3. Phương pháp phân tích ...................................................................................................................... 4"),
    createParagraph("II. THU THẬP, KHÁM PHÁ VÀ TIỀN XỬ LÝ DỮ LIỆU ................................................................ 5", { bold: true }),
    createParagraph("   1. Thu thâp dữ liệu ............................................................................................................................ 5"),
    createParagraph("   2. Phân tích dữ liệu khám phá (EDA) ...................................................................................................... 6"),
    createParagraph("   3. Tiền xử lý và làm sạch dữ liệu ........................................................................................................... 8"),
    createParagraph("III. BIẾN ĐỔI DỮ LIỆU VÀ CÁC VIEW PHÂN TÍCH ....................................................................... 10", { bold: true }),
    createParagraph("   1. Cleaned Views (Tầng Cơ sở dữ liệu) ................................................................................................. 10"),
    createParagraph("   2. Analysis Views (Tầng Tổng hợp) ........................................................................................................ 10"),
    createParagraph("IV. PHÂN TÍCH CHI TIẾT TRÊN JUPYTER NOTEBOOKS & INSIGHTS .................................... 11", { bold: true }),
    createParagraph("   1. P2_01_EDA.ipynb — Tổng quan kinh doanh & RFM ............................................................................ 11"),
    createParagraph("   2. P2_02_customer_map.ipynb — Phân tích Địa lý .................................................................................... 12"),
    createParagraph("   3. P2_03_payments.ipynb — Hành vi thanh toán .................................................................................... 13"),
    createParagraph("V. TRIỂN KHAI HỆ THỐNG STREAMLIT DASHBOARD ......................................................... 14", { bold: true }),
    createParagraph("   1. Kết nối cơ sở dữ liệu & Tải bản đồ offline .................................─────────────────── 14"),
    createParagraph("   2. Thiết kế giao diện và định tuyến đa trang .................................──────────────────── 14"),
    new Paragraph({ children: [new PageBreak()] })
);

// 3. CHƯƠNG I: HIỂU VẤN ĐỀ VÀ PHƯƠNG PHÁP PHÂN TÍCH
children.push(
    createHeading("I. HIỂU VẤN ĐỀ VÀ PHƯƠNG PHÁP PHÂN TÍCH", 1),
    createHeading("1. Phát biểu bài toán", 2),
    createParagraph("• Bối cảnh dự án: Dự án tập trung vào phân tích hoạt động của nền tảng thương mại điện tử Olist tại Brazil. Olist hoạt động như một giải pháp phần mềm dạng dịch vụ (SaaS) kết nối các cửa hàng bán lẻ vừa và nhỏ với các cổng thương mại điện tử lớn trên toàn lãnh thổ Brazil mà không cần họ phải tự vận hành marketing hay hệ thống phân phối phức tạp. Cơ sở dữ liệu của dự án ánh xạ thông tin từ khách hàng, người bán, sản phẩm, thanh toán đến đánh giá của người dùng từ năm 2016 đến 2018.", { italic: true }),
    createParagraph("• Xác định thách thức / Nút thắt thực tế của doanh nghiệp: Nền tảng Olist đối mặt với các vấn đề vận hành cốt lõi sau:"),
    createBullet("Sự chậm trễ và chênh lệch cực lớn về hiệu quả logistics giữa các bang, đặc biệt là giữa vùng Đông Nam trù phú và vùng phía Bắc xa xôi."),
    createBullet("Mối tương quan rõ rệt giữa thời gian giao hàng kéo dài và tỷ lệ đánh giá thấp từ khách hàng (1-2 sao), đe dọa đến uy tín thương hiệu."),
    createBullet("Sự mất cân bằng cung cầu về mặt địa lý khi phần lớn người bán (sellers) tập trung tại bang São Paulo trong khi khách hàng phân bố khắp cả nước."),
    createBullet("Phương thức thanh toán Boleto (hình thức thanh toán tiền mặt tại cửa hàng/ngân hàng phổ biến ở Brazil) gây ra độ trễ trong quá trình duyệt đơn."),
    createParagraph("• Ý nghĩa của bài toán: Việc giải quyết triệt để nút thắt logistics và tối ưu hóa trải nghiệm khách hàng sẽ giúp Olist giảm tỷ lệ rời bỏ nền tảng của cả người bán lẫn người mua, giảm chi phí vận chuyển trung bình và tối đa hóa giá trị vòng đời khách hàng (LTV) thông qua các chiến dịch tiếp thị hướng đối tượng."),
    
    createHeading("2. Mục tiêu dự án", 2),
    createParagraph("Học viên cần phân rã mục tiêu dự án thành các cấp rõ ràng như sau:", { italic: true }),
    createParagraph("• Mục tiêu tổng quát: Xây dựng hệ thống phân tích dữ liệu toàn diện trên SQL Server kết hợp với các Jupyter Notebook Python để trực quan hóa hiệu quả kinh doanh, phân khúc khách hàng, hỗ trợ đưa ra các quyết định vận hành chính xác."),
    createParagraph("• Mục tiêu chi tiết:"),
    createBullet("Thiết lập hệ thống cơ sở dữ liệu quan hệ đồng bộ, giải quyết triệt để lỗi kiểu dữ liệu thô và tối ưu hóa chỉ mục (indexes)."),
    createBullet("Xây dựng 4 Cleaned Views và 3 Analysis Views để chuẩn hóa quy trình tính toán doanh thu, thời gian giao hàng và các chỉ số RFM."),
    createBullet("Triển khai phân khúc khách hàng RFM bằng kỹ thuật chia nhóm phân vị (quantiles) để xác định các tập khách hàng mục tiêu."),
    createBullet("Phát triển ứng dụng Streamlit Dashboard tương tác đa trang, tải dữ liệu nhanh chóng và hỗ trợ truy cập ngoại tuyến (offline)."),

    createHeading("3. Phương pháp phân tích", 2),
    createParagraph("• Loại phân tích: Dự án kết hợp hài hòa giữa Phân tích mô tả (Descriptive Analysis - nhằm tóm tắt kết quả doanh thu, lượng đơn hàng theo tháng/quý) và Phân tích chẩn đoán (Diagnostic Analysis - nhằm làm rõ nguyên nhân giao hàng chậm trễ ảnh hưởng thế nào đến đánh giá của người dùng thông qua ma trận tương quan và biểu đồ hộp)."),
    createParagraph("• Lý do lựa chọn: Phương pháp này giúp tách biệt vai trò xử lý của hệ thống: SQL Server đảm nhận toàn bộ các phép tính toán lớn và biến đổi dữ liệu nhờ hiệu năng truy vấn cao, trong khi Python chịu trách nhiệm vẽ các biểu đồ tương tác sắc nét và hiển thị dashboard. Điều này tối ưu hóa tài nguyên phần cứng cục bộ và tăng tốc độ phản hồi của dashboard."),
    new Paragraph({ children: [new PageBreak()] })
);

// 4. CHƯƠNG II: THU THẬP, KHÁM PHÁ VÀ TIỀN XỬ LÝ DỮ LIỆU
children.push(
    createHeading("II. THU THẬP, KHÁM PHÁ VÀ TIỀN XỬ LÝ DỮ LIỆU", 1),
    createHeading("1. Thu thâp dữ liệu", 2),
    createParagraph("• Nguồn dữ liệu: Dữ liệu được thu thập từ Kaggle Brazil E-Commerce Dataset (9 file CSV) mô phỏng các đơn hàng thực tế của Olist."),
    createParagraph("• Sơ đồ cơ sở dữ liệu: Cơ quan dữ liệu thiết kế theo sơ đồ hình sao (Star-like Schema) liên kết 9 bảng thô qua các ràng buộc Primary Key (PK) và Foreign Key (FK) nghiêm ngặt để đảm bảo toàn vẹn dữ liệu."),
    createParagraph("• Từ điển dữ liệu mẫu (Ví dụ minh họa bảng Orders):"),
    createTable(
        ["Tên Bảng", "Tên Cột", "Kiểu Dữ Liệu", "Mô tả / Ý nghĩa"],
        [
            ["olist_orders_dataset", "order_id", "VARCHAR(50)", "Khóa chính (PK) - Mã đơn hàng duy nhất"],
            ["olist_orders_dataset", "customer_id", "VARCHAR(50)", "Khóa ngoại (FK) - Mã lượt mua của khách hàng"],
            ["olist_orders_dataset", "order_status", "VARCHAR(50)", "Trạng thái của đơn hàng (delivered, canceled,...)"]
        ],
        [25, 25, 20, 30],
        AlignmentType.LEFT
    ),

    createHeading("2. Phân tích dữ liệu khám phá (EDA)", 2),
    createParagraph("Học viên sử dụng dữ liệu thực tế đã truy vấn được từ hệ thống cơ sở dữ liệu SQL Server local để cấu hình các bảng số liệu sau:", { italic: true }),
    createParagraph("• Hồ sơ kích thước tập dữ liệu thô (Raw Dataset Size Profile):"),
    createTable(
        ["Tên Bảng Dữ Liệu", "Số Dòng (Rows)", "Số Cột (Columns)"],
        [
            ["olist_orders_dataset", "99,441", "13 (bao gồm các trường thô cũ _old)"],
            ["olist_order_items_dataset", "112,650", "10"],
            ["olist_customers_dataset", "99,441", "5"],
            ["olist_order_payments_dataset", "103,886", "6"],
            ["olist_order_reviews_dataset", "99,224", "8"],
            ["olist_products_dataset", "32,951", "9"],
            ["olist_sellers_dataset", "3,095", "4"],
            ["olist_geolocation_dataset", "19,177 (sau khi gộp nhóm zip code)", "5"],
            ["product_category_name_translation", "71", "2"]
        ],
        [40, 30, 30]
    ),
    
    createParagraph("• Số liệu thống kê mô tả biến số lượng (Descriptive Statistics - Numerical Variables):"),
    createTable(
        ["Tên Bảng", "Tên Cột", "Trung Bình (Mean)", "Trung Vị (Median)", "Độ Lệch Chuẩn (Std)", "Nhỏ Nhất (Min)", "Lớn Nhất (Max)"],
        [
            ["order_items", "price", "120.65", "74.99", "183.63", "0.85", "6,735.00"],
            ["order_items", "freight_value", "19.99", "16.26", "15.81", "0.00", "409.68"],
            ["payments", "payment_value", "154.10", "100.00", "217.49", "0.00", "13,664.10"],
            ["payments", "payment_installments", "2.85", "1.00", "2.69", "0.00", "24.00"],
            ["reviews", "review_score", "4.09", "5.00", "1.35", "1.00", "5.00"],
            ["products", "product_weight_g", "2,276.47", "700.00", "4,282.04", "0.00", "40,425.00"],
            ["products", "product_photos_qty", "2.19", "1.00", "1.74", "1.00", "20.00"]
        ],
        [15, 15, 14, 14, 14, 14, 14]
    ),

    createParagraph("• Số liệu thống kê mô tả biến phân loại (Descriptive Statistics - Categorical Variables):"),
    createTable(
        ["Tên Bảng", "Tên Cột", "Số Giá Trị Duy Nhất", "Giá Trị Xuất Hiện Nhiều Nhất", "Số Lần Xuất Hiện", "Tỷ Lệ Phần Trăm"],
        [
            ["customers", "customer_state", "27", "SP (São Paulo)", "41,746", "41.98%"],
            ["sellers", "seller_state", "23", "SP (São Paulo)", "1,849", "59.74%"],
            ["payments", "payment_type", "5", "credit_card", "76,795", "73.92%"],
            ["orders", "order_status", "8", "delivered", "96,478", "97.02%"]
        ],
        [20, 20, 20, 20, 10, 10]
    ),
    
    createParagraph("• Nhận xét định tính ban đầu: Các số liệu thống kê chỉ ra sự tập trung kinh tế rõ nét tại bang São Paulo khi bang này chiếm tới 42% lượng người mua và gần 60% tổng lượng người bán. Credit card là phương thức thanh toán chủ đạo chiếm 74% số giao dịch. Điểm đánh giá trung bình tương đối tốt (4.09/5 sao) nhưng độ lệch chuẩn 1.35 cho thấy lượng đánh giá cực đoan 1-2 sao vẫn còn nhiều."),
    new Paragraph({ children: [new PageBreak()] })
);

// 5. CHƯƠNG II: TIẾN TRÌNH LÀM SẠCH VÀ TIỀN XỬ LÝ
children.push(
    createHeading("3. Tiền xử lý và làm sạch dữ liệu", 2),
    createParagraph("• Xử lý giá trị khuyết thiếu (Missing Values Imputation):"),
    createTable(
        ["Tên Bảng", "Cột Dữ Liệu", "Số Lượng Dòng Khuyết", "Tỷ Lệ Khuyết", "Phương Pháp Xử Lý / Lý Do"],
        [
            ["orders", "order_approved_at", "160", "0.16%", "Giữ nguyên NULL - Đơn hàng bị hủy trước khi duyệt thanh toán."],
            ["orders", "order_delivered_carrier_date", "1,783", "1.79%", "Giữ nguyên NULL - Đơn hàng bị hủy trước khi giao cho đơn vị vận chuyển."],
            ["orders", "order_delivered_customer_date", "2,965", "2.98%", "Giữ nguyên NULL - Đơn hàng chưa giao tới tay khách hàng."],
            ["reviews", "review_comment_title", "87,656", "88.34%", "Giữ nguyên NULL - Khách hàng không ghi tiêu đề bình luận."],
            ["reviews", "review_comment_message", "58,247", "58.70%", "Giữ nguyên NULL - Khách hàng không để lại bình luận chi tiết."],
            ["products", "product_category_name", "610", "1.85%", "Điền chuỗi 'unknown' để tránh mất mát dòng khi JOIN dịch tên danh mục."],
            ["products", "product_weight_g", "2", "0.01%", "Thay thế bằng giá trị trung vị của danh mục sản phẩm tương ứng."]
        ],
        [15, 20, 15, 15, 35],
        AlignmentType.LEFT
    ),

    createParagraph("• Phát hiện và xử lý giá trị ngoại lai (Outliers):"),
    createBullet("Ngoại lai logistics: Các đơn hàng có thời gian giao vượt quá 60 ngày hoặc có giá trị âm (lỗi nhập liệu) được lọc bỏ khỏi view phân tích vận chuyển."),
    createBullet("Ngoại lai giá trị chi tiêu: Các giao dịch có giá trị thanh toán lớn hơn R$ 2000 được lược bỏ trong các biểu đồ phân bổ thanh toán để tránh bóp méo biểu đồ histogram."),
    createParagraph("• Chuyển đổi kiểu dữ liệu (Date & Numeric Type Conversions):"),
    createBullet("Chuyển đổi kiểu ngày: Sử dụng TRY_CAST để đổi 8 cột thời gian thô từ VARCHAR sang DATETIME2 trong file Date_Parsing.SQL."),
    createBullet("Chuyển đổi kiểu số: Chuyển đổi giá sản phẩm, phí vận chuyển và số tiền thanh toán sang DECIMAL(10,2) trong file Numeric_Parsing.SQL."),
    createParagraph("• Kỹ nghệ đặc trưng (Feature Engineering) & Mã hóa (Encoding):"),
    createBullet("Tạo cột delivery_duration_days: Tính bằng DATEDIFF(day, order_purchase_timestamp, order_delivered_customer_date) trực tiếp trong view."),
    createBullet("Tạo cột delivery_delay_days: Tính bằng DATEDIFF(day, order_estimated_delivery_date, order_delivered_customer_date)."),
    createBullet("Mã hóa One-Hot (One-Hot Encoding) được áp dụng cho cột payment_type trong module Python."),
    createBullet("Mã hóa nhãn (Label Encoding) được sử dụng cho các bang địa lý nhằm chuẩn bị cho mô hình hóa."),
    new Paragraph({ children: [new PageBreak()] })
);

// 6. CHƯƠNG III: BIẾN ĐỔI DỮ LIỆU VÀ CÁC VIEW PHÂN TÍCH
children.push(
    createHeading("III. BIẾN ĐỔI DỮ LIỆU VÀ CÁC VIEW PHÂN TÍCH", 1),
    createHeading("1. Cleaned Views (Tầng Cơ sở dữ liệu)", 2),
    createParagraph("Tầng Cleaned Views được triển khai chính thức trong hệ quản trị cơ sở dữ liệu để làm sạch các bảng thô và được chia thành 4 View sau:"),
    createTable(
        ["Tên View", "Bảng Nguồn", "Logic Lọc / Điều Kiện", "Ý Nghĩa Phân Tích"],
        [
            ["Cleaned_Orders", "olist_orders_dataset", "status = 'delivered' AND delivered_customer_date IS NOT NULL", "Lọc các đơn giao thành công, tính sẵn số ngày giao hàng"],
            ["Cleaned_Customers", "olist_customers_dataset", "zip_prefix, city, state IS NOT NULL", "Loại bỏ khách hàng thiếu thông tin địa lý"],
            ["Cleaned_Orders_Payments", "olist_order_payments_dataset", "payment_value > 0 AND payment_type IS NOT NULL", "Loại bỏ các giao dịch lỗi giá trị bằng 0"],
            ["Cleaned_Orders_Items", "olist_order_items_dataset", "Đồng bộ dữ liệu và định dạng DECIMAL của giá", "Lớp trừu tượng quản lý chi tiết mặt hàng"]
        ],
        [25, 25, 25, 25],
        AlignmentType.LEFT
    ),

    createHeading("2. Analysis Views (Tầng Tổng hợp)", 2),
    createParagraph("Tầng Analysis Views tổng hợp các dữ liệu sạch từ tầng dưới để trực quan hóa nhanh trên Streamlit dashboard và phục vụ EDA:"),
    createTable(
        ["Tên View Phân Tích", "Bảng Nguồn Liên Kết", "Trường Thông Tin Đầu Ra Chính", "Mục Tiêu Phân Tích"],
        [
            ["Revenue_Analysis", "Cleaned_Orders, Cleaned_Orders_Items", "year, quarter, month, product_revenue, freight_revenue, total_revenue, orders_count", "Phân tích doanh thu hàng quý và xu hướng doanh thu hàng tháng."],
            ["Delivery_Tracking", "Cleaned_Orders, Cleaned_Customers", "state, avg_delivery_days, min_delivery_days, max_delivery_days, total_orders", "Đo lường thời gian giao hàng trung bình và logistics theo bang."],
            ["RFM_Aggregation", "Cleaned_Orders, Cleaned_Customers, Cleaned_Orders_Payments", "customer_unique_id, recency_days, frequency, monetary_total", "Tính toán chỉ số RFM phục vụ phân khúc khách hàng."]
        ],
        [25, 25, 25, 25],
        AlignmentType.LEFT
    ),
    new Paragraph({ children: [new PageBreak()] })
);

// 7. CHƯƠNG IV: PHÂN TÍCH CHI TIẾT TRÊN JUPYTER NOTEBOOKS & INSIGHTS
children.push(
    createHeading("IV. PHÂN TÍCH CHI TIẾT TRÊN JUPYTER NOTEBOOKS & INSIGHTS", 1),
    createHeading("1. P2_01_EDA.ipynb — Tổng quan kinh doanh & RFM", 2),
    createParagraph("• Các phân tích cốt lõi đã triển khai trong notebook P2_01_EDA.ipynb bao gồm:"),
    createBullet("Biểu đồ doanh thu 15 danh mục sản phẩm hàng đầu: Xác định danh mục mang lại doanh thu cao nhất (ví dụ: beleza_saude, relogios_presentes)."),
    createBullet("Heatmap giờ đặt hàng × thứ trong tuần: Phân tích hành vi đặt hàng theo thời gian, cho thấy đơn đặt hàng tập trung nhiều vào các ngày làm việc (Thứ 2 đến Thứ 6) trong khung giờ 10:00–14:00 và 20:00–22:00."),
    createBullet("Biểu đồ phân phối giá trị đơn hàng (AOV = R$ 137.75): Cho thấy phần lớn đơn hàng có giá trị nhỏ, tập trung ở mức R$ 50–180."),
    createBullet("Ma trận tương quan (Correlation Matrix): Chỉ ra mối tương quan nghịch rõ rệt giữa thời gian giao nhận (delivery_days) và điểm số đánh giá của khách hàng (review_score) là -0.33. Điều này giải thích rằng giao hàng càng trễ sẽ làm giảm đáng kể mức độ hài lòng."),
    createBullet("Phân khúc khách hàng RFM: Phân nhóm khách hàng thành các tập Champions, Loyal, Recent, At Risk, Lost dựa trên thuật toán qcut và hiển thị biểu đồ phân bố trực quan."),

    createHeading("2. P2_02_customer_map.ipynb — Phân tích Địa lý", 2),
    createParagraph("• Phân tích không gian địa lý tập trung vào phân bổ địa phương của khách hàng và sellers:"),
    createBullet("Bản đồ Choropleth phân bố đơn hàng: Trực quan hóa mật độ đơn hàng theo bang dựa trên file brazil_geo.json. Kết quả chỉ ra bang São Paulo (SP) chiếm thị phần áp đảo với gần 42% tổng đơn hàng cả nước."),
    createBullet("Bản đồ nhiệt mật độ vị trí (Folium Heatmap): Hiển thị tọa độ vĩ độ/kinh độ khách hàng thực tế sau khi lọc bỏ nhiễu. Mật độ cư dân mua hàng dày đặc dọc bờ biển phía Đông Nam và thưa thớt ở vùng nội địa rừng rậm Amazon."),
    createBullet("Top 10 thành phố có lượng đơn lớn nhất: São Paulo và Rio de Janeiro là hai thành phố dẫn đầu vượt trội."),

    createHeading("3. P2_03_payments.ipynb — Hành vi thanh toán", 2),
    createParagraph("• Phân tích hành vi tài chính của người tiêu dùng Brazil:"),
    createBullet("Tỷ lệ phương thức thanh toán: Donut chart chỉ ra Credit Card chiếm 73.92% lượng đơn đặt hàng, tiếp theo là Boleto chiếm 19.04%."),
    createBullet("Phân bố số kỳ trả góp (Installments): Phần lớn người dùng trả thẳng (1 kỳ) chiếm 35%, tuy nhiên số lượng người dùng lựa chọn trả góp nhỏ (từ 2 đến 6 kỳ) chiếm tỷ lệ cộng gộp lên tới 48%."),
    createBullet("GMV theo tháng chia theo phương thức (Stacked Area): Cho thấy Credit Card đóng góp trên 80% tổng giá trị GMV của sàn thương mại điện tử Olist."),
    new Paragraph({ children: [new PageBreak()] })
);

// 8. CHƯƠNG V: TRIỂN KHAI HỆ THỐNG STREAMLIT DASHBOARD
children.push(
    createHeading("V. TRIỂN KHAI HỆ THỐNG STREAMLIT DASHBOARD", 1),
    createHeading("1. Kết nối cơ sở dữ liệu & Tải bản đồ offline", 2),
    createParagraph("• Ứng dụng Streamlit Dashboard tương tác được kết nối trực tiếp với SQL Server thông qua SQLAlchemy và thư viện pyodbc."),
    createParagraph("• Cấu hình kết nối an toàn sử dụng ODBC Driver 18 với tùy chọn tắt kiểm tra chứng chỉ SSL (Encrypt=no) để tương thích hoàn toàn với môi trường máy người dùng."),
    createParagraph("• Tối ưu hóa bản đồ: Nhằm giải quyết vấn đề trễ mạng khi tải bản đồ địa lý Brazil, hệ thống được cấu hình để tự động kiểm tra và tải tệp bản đồ cục bộ brazil_geo.json từ đĩa cứng trước. Nếu không có, hệ thống mới gửi yêu cầu tải từ GitHub. Điều này giúp loại bỏ độ trễ phản hồi trang map xuống 0 giây và hỗ trợ hoàn toàn việc demo ngoại tuyến."),

    createHeading("2. Thiết kế giao diện và định tuyến đa trang", 2),
    createParagraph("• Giao diện sử dụng cấu trúc Multi-page Apps với 3 trang chuyên biệt:"),
    createBullet("Trang Tổng Quan Kinh Doanh (Overview): Hiển thị các thẻ KPI thời gian thực (GMV, AOV, tỷ lệ giao hàng thành công) và xu hướng đặt hàng hàng tháng."),
    createBullet("Trang Bản Đồ Địa Lý (Geography): Tích hợp bản đồ Choropleth và Folium Heatmap động hỗ trợ zoom và tương tác trực tiếp."),
    createBullet("Trang Phân Tích Thanh Toán (Payments): Hiển thị chi tiết hành vi trả góp và dòng tiền GMV."),
    createParagraph("• Bộ lọc sidebar tương tác động: Cho phép lọc theo khoảng ngày (Date Range) và theo bang (States). Khi bộ lọc thay đổi, dữ liệu trong session_state tự động cập nhật và đồng bộ tức thì trên toàn bộ các trang con.")
);

// 9. KHỞI TẠO TÀI LIỆU VÀ ĐÓNG GÓI
const doc = new Document({
    sections: [{
        properties: {},
        children: children
    }]
});

Packer.toBuffer(doc).then((buffer) => {
    fs.writeFileSync("Olist_Schema_EDA_Report.docx", buffer);
    console.log("SUCCESS: Da tao file Olist_Schema_EDA_Report.docx trong thu muc workspace!");
}).catch((err) => {
    console.error("ERROR: Gap loi khi tao file DOCX:", err);
});
