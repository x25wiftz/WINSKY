<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ระบบตรวจสอบข้อมูลลูกค้า</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
    <link href="https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;600&display=swap" rel="stylesheet">
    
    <style>
        body {
            font-family: 'Prompt', sans-serif;
            background-color: #f4f6f9;
        }
        .card-custom {
            border: none;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            margin-bottom: 20px;
        }
        .card-header-custom {
            background-color: #0d6efd;
            color: white;
            border-radius: 12px 12px 0 0 !important;
            font-weight: 600;
        }
        .info-label {
            color: #6c757d;
            font-size: 0.9rem;
        }
        .info-value {
            font-weight: 500;
            color: #212529;
        }
        .status-active {
            color: #198754;
            font-weight: bold;
        }
        .product-card {
            border-left: 5px solid #0d6efd;
            transition: transform 0.2s;
        }
        .product-card:hover {
            transform: translateY(-3px);
        }
        .loading-spinner {
            display: none;
        }
    </style>
</head>
<body>

<div class="container py-5">
    <div class="row justify-content-center">
        <div class="col-lg-10">
            
            <div class="text-center mb-4">
                <h3 class="fw-bold"><i class="bi bi-search"></i> ตรวจสอบข้อมูลลูกค้า</h3>
                <p class="text-muted">ค้นหาด้วยเบอร์โทรศัพท์ (10 หลัก) หรือ เลขบัตรประชาชน (13 หลัก)</p>
            </div>

            <div class="card card-custom p-4 mb-4">
                <div class="input-group input-group-lg">
                    <input type="text" id="searchInput" class="form-control" placeholder="กรอกเบอร์โทรหรือเลขบัตรประชาชน..." onkeypress="handleEnter(event)">
                    <button class="btn btn-primary px-4" type="button" onclick="searchData()">
                        <i class="bi bi-search"></i> ค้นหา
                    </button>
                </div>
                <div id="errorMsg" class="text-danger mt-2" style="display:none;"></div>
            </div>

            <div id="loading" class="text-center loading-spinner my-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2">กำลังดึงข้อมูล...</p>
            </div>

            <div id="resultArea" style="display: none;">
                
                <div class="card card-custom">
                    <div class="card-header card-header-custom">
                        <i class="bi bi-person-vcard"></i> ข้อมูลส่วนตัว (Customer Profile)
                    </div>
                    <div class="card-body">
                        <div class="row g-3" id="customerInfo">
                            </div>
                    </div>
                </div>

                <h5 class="fw-bold mb-3"><i class="bi bi-sim"></i> รายการสินค้าที่จดทะเบียน (Products)</h5>
                <div class="row" id="productList">
                    </div>

            </div>

        </div>
    </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>

<script>
    function handleEnter(e) {
        if(e.key === 'Enter') searchData();
    }

    async function searchData() {
        const input = document.getElementById('searchInput').value.trim();
        const resultArea = document.getElementById('resultArea');
        const loading = document.getElementById('loading');
        const errorMsg = document.getElementById('errorMsg');

        // Reset UI
        resultArea.style.display = 'none';
        errorMsg.style.display = 'none';
        
        // Validation Logic
        let type = '';
        if (/^\d{10}$/.test(input)) {
            type = 'phone';
        } else if (/^\d{13}$/.test(input)) {
            type = 'idcard';
        } else {
            Swal.fire({
                icon: 'warning',
                title: 'รูปแบบไม่ถูกต้อง',
                text: 'กรุณากรอกเบอร์โทรศัพท์ 10 หลัก หรือเลขบัตรประชาชน 13 หลัก (ตัวเลขเท่านั้น)'
            });
            return;
        }

        // Show Loading
        loading.style.display = 'block';

        try {
            // Call API
            const response = await fetch(`api.php?type=${type}&value=${input}`);
            
            // เช็คว่า HTTP Response OK ไหม
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            loading.style.display = 'none';

            // console.log(data); // เปิดบรรทัดนี้ดูใน F12 หากต้องการ Debug

            if (data.status === 'success') {
                // *** แก้ไขจุดนี้ครับ (ลบ .response ออก) ***
                // เข้าถึง data.customer['response-data'] โดยตรง
                renderCustomer(data.customer['response-data']); 
                renderProducts(data.products['response-data']);
                
                resultArea.style.display = 'block';
            } else {
                Swal.fire({
                    icon: 'error',
                    title: 'ไม่พบข้อมูล',
                    text: 'ไม่พบข้อมูลในระบบ หรือรูปแบบข้อมูลไม่ถูกต้อง'
                });
            }

        } catch (error) {
            console.error('Error details:', error); // ดู Error จริงๆ ใน Console
            loading.style.display = 'none';
            Swal.fire({
                icon: 'error',
                title: 'เกิดข้อผิดพลาด',
                text: 'การดึงข้อมูลล้มเหลว (ตรวจสอบ Console เพื่อดูรายละเอียด)'
            });
        }
    }

    function renderCustomer(custData) {
        // เพิ่มการเช็คเพื่อป้องกัน Error หากข้อมูลมาไม่ครบ
        if (!custData) return;

        const html = `
            <div class="col-md-4">
                <div class="info-label">ชื่อ-นามสกุล</div>
                <div class="info-value fs-5">${custData.title || ''}${custData.firstname || ''} ${custData.lastname || ''}</div>
            </div>
            <div class="col-md-4">
                <div class="info-label">เลขบัตรประชาชน</div>
                <div class="info-value">${custData['id-number'] || '-'}</div>
            </div>
            <div class="col-md-4">
                <div class="info-label">วันเกิด</div>
                <div class="info-value">${formatDate(custData.birthdate)}</div>
            </div>
             <div class="col-md-4">
                <div class="info-label">เบอร์ติดต่อหลัก</div>
                <div class="info-value">${custData['contact-mobile-number'] || '-'}</div>
            </div>
            <div class="col-md-8">
                <div class="info-label">ที่อยู่ตามบัตร</div>
                <div class="info-value">${formatAddress(custData['address-list']?.CUSTOMER_ADDRESS)}</div>
            </div>
        `;
        document.getElementById('customerInfo').innerHTML = html;
    }

    function renderProducts(prodData) {
        const container = document.getElementById('productList');
        container.innerHTML = ''; 

        // ตรวจสอบ path ให้แม่นยำขึ้น
        if (!prodData || !prodData.customer || !prodData.customer['installed-products']) {
            container.innerHTML = '<div class="col-12 text-center text-muted">ไม่พบรายการสินค้า</div>';
            return;
        }

        const products = prodData.customer['installed-products'];

        products.forEach(p => {
            const statusClass = p['product-status'] && p['product-status'].toLowerCase() === 'active' ? 'bg-success' : 'bg-secondary';
            const props = p['product-properties'] || {};
            const billing = p['address-list']?.BILLING_ADDRESS;

            const cardHtml = `
                <div class="col-md-6 mb-4">
                    <div class="card card-custom product-card h-100">
                        <div class="card-body">
                            <div class="d-flex justify-content-between align-items-start mb-2">
                                <h4 class="fw-bold text-primary mb-0">${p['product-id-number'] || '-'}</h4>
                                <span class="badge ${statusClass}">${p['product-status'] || 'Unknown'}</span>
                            </div>
                            
                            <p class="text-muted small mb-2">
                                <i class="bi bi-sim"></i> ${p['mobile-servicetype'] || '-'} | 
                                <i class="bi bi-calendar-check"></i> เปิดเบอร์: ${props['ACTIVATED-DATE'] || '-'}
                            </p>
                            
                            <hr>
                            
                            <div class="mb-2">
                                <span class="info-label d-block">แพ็กเกจหลัก:</span>
                                <span class="info-value text-dark">${p['product-description'] || '-'}</span>
                            </div>

                             <div class="mb-2">
                                <span class="info-label d-block">บริษัท:</span>
                                <span class="small text-secondary">${p['company-name'] || p['company-code'] || '-'}</span>
                            </div>

                            <div class="mt-3 bg-light p-2 rounded border">
                                <small class="text-muted"><i class="bi bi-geo-alt"></i> ที่อยู่จัดส่งบิล:</small><br>
                                <small>${formatAddress(billing)}</small>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            container.innerHTML += cardHtml;
        });
    }

    // Helper Functions
    function formatDate(dateString) {
        if (!dateString) return '-';
        const d = new Date(dateString);
        if(isNaN(d.getTime())) return dateString;
        return d.toLocaleDateString('th-TH', { day: 'numeric', month: 'long', year: 'numeric' });
    }

    function formatAddress(addr) {
        if (!addr) return '-';
        let parts = [];
        if (addr.number) parts.push(addr.number);
        if (addr.moo && addr.moo !== '-') parts.push("ม."+addr.moo);
        if (addr.village) parts.push(addr.village);
        if (addr.building && addr.building !== '-') parts.push(addr.building);
        if (addr.soi && addr.soi !== '-') parts.push("ซ."+addr.soi);
        if (addr.street && addr.street !== '-') parts.push("ถ."+addr.street);
        if (addr['sub-district']) parts.push("ต."+addr['sub-district']);
        if (addr.district) parts.push("อ."+addr.district);
        if (addr.province) parts.push("จ."+addr.province);
        if (addr.zip) parts.push(addr.zip);
        return parts.join(' ');
    }
</script>

</body>
</html>