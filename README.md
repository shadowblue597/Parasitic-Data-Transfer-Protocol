# PDTP - 寄生資料傳輸協定

## 專案簡介

PDTP（Parasitic Data Transfer Protocol）是一個用 Python 實現的寄生資料傳輸協定。該協定設計用於在網路環境中進行資料傳輸，支援訊息傳遞、檔案傳輸以及請求-回應模式。

## 功能特性

- 🔄 支援多種通訊類型（回應、訊息傳輸、檔案傳輸、請求等）
- 📦 自動資料分塊處理，支援大檔案傳輸
- 🔐 內建校驗和機制確保資料完整性
- 🌐 支援 IPv4 位址格式的來源位址和目標位址
- 📝 支援文字訊息和二進位資料傳輸

## 協定結構

PDTP 協定包含以下欄位：

| 欄位 | 位元組位置 | 長度 | 描述 |
|------|----------|------|------|
| 通訊類型 | 0 | 1位元組 | 0:回應, 1:訊息, 2:檔案, 3:請求訊息, 4:請求檔案, 255:錯誤 |
| 通訊代碼 | 1 | 1位元組 | 根據通訊類型有不同含義 |
| 填充欄位 | 2-3 | 2位元組 | 隨機種子 (0-65535) |
| 總區塊數 | 4-5 | 2位元組 | 資料分塊總數 |
| 區塊序列號 | 6-7 | 2位元組 | 目前區塊的序列號 |
| 總長度 | 8-9 | 2位元組 | PDTP 封包的總長度 |
| 校驗和 | 10-11 | 2位元組 | 資料完整性校驗 |
| 來源位址 | 12-15 | 4位元組 | IPv4 格式來源位址 |
| 目標位址 | 16-19 | 4位元組 | IPv4 格式目標位址 |

## 安裝要求

- Python 3.6+
- 無額外相依套件

## 使用方法

### 基本用法

```python
from PDTP import PDTP, PDTP_SEND, PDTP_RECV

# 建立發送端
sender = PDTP_SEND(
    type=1,              # 訊息傳輸
    code=0,              # 文字訊息
    src_addr="192.168.1.1",
    dst_addr="192.168.1.2",
    msg="Hello, PDTP!"
)

# 取得資料封包
packet = sender.packet

# 建立接收端
receiver = PDTP_RECV(packet)

# 檢查是否為有效的 PDTP 封包
if receiver.is_PDTP:
    print(f"收到訊息: {receiver.send_msg.decode()}")
    print(f"來源位址: {receiver.src_addr}")
    print(f"目標位址: {receiver.dst_addr}")
```

### 檔案傳輸範例

```python
# 傳送檔案
with open("example.txt", "rb") as f:
    file_data = f.read()

file_sender = PDTP_SEND(
    type=2,              # 檔案傳輸
    code=0,              # 預設
    src_addr="192.168.1.1",
    dst_addr="192.168.1.2",
    msg=file_data
)

# 處理多個資料區塊
while file_sender.block_sn < file_sender.num_block:
    packet = file_sender.packet
    # 傳送 packet...
    
    # 移動到下一個區塊
    if file_sender.block_sn < file_sender.num_block - 1:
        file_sender.msg_control("forward")
```

### 請求-回應模式

```python
# 傳送請求
request = PDTP_SEND(
    type=3,              # 請求訊息
    code=0,              # 請求文字訊息
    src_addr="192.168.1.1",
    dst_addr="192.168.1.2",
    msg="請求狀態資訊"
)

# 建立回應
response = PDTP_SEND(
    type=0,              # 回應
    code=1,              # 回應訊息
    src_addr="192.168.1.2",
    dst_addr="192.168.1.1",
    msg="系統運行正常"
)
```

## 類別說明

### PDTP 基底類別

基礎協定類別，包含所有核心功能：

- `initialise()`: 初始化協定參數
- `msg_control()`: 控制訊息區塊的處理
- `calculate_checksum()`: 計算校驗和
- `packet_analyser()`: 分析接收到的資料封包

### PDTP_SEND 傳送類別

繼承自 PDTP，用於建立和傳送資料封包：

```python
sender = PDTP_SEND(type, code, src_addr, dst_addr, msg)
```

### PDTP_RECV 接收類別

繼承自 PDTP，用於接收和解析資料封包：

```python
receiver = PDTP_RECV(packet)
```

## 通訊類型說明

| 類型 | 值 | 描述 |
|------|----|----- |
| 回應 | 0 | 對接收到的訊息進行回應 |
| 訊息傳輸 | 1 | 傳送文字訊息 |
| 檔案傳輸 | 2 | 傳送檔案資料 |
| 請求訊息 | 3 | 請求對方傳送訊息 |
| 請求檔案 | 4 | 請求對方傳送檔案 |
| 錯誤 | 255 | 錯誤狀態 |

## 資料限制

- 每個資料區塊最大 32,768 位元組
- 最大支援 65,535 個資料區塊
- 對於超大檔案（大於 65535 × 32768 位元組），協定會自動分割成多個部分

## 錯誤處理

協定包含內建的錯誤處理機制：

- 校驗和驗證確保資料完整性
- 自動檢測資料封包格式錯誤
- 對超大檔案的處理和錯誤回應

## 開發者

此協定實作包含完整的資料封裝、傳輸和解析功能，適用於需要可靠資料傳輸的網路應用場景。

## 授權條款

本專案採用開源授權條款，具體授權資訊請查看專案根目錄下的 LICENSE 檔案。

---

如有問題或建議，歡迎提交 Issue 或 Pull Request。
