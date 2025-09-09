import random
import struct

# Parasitic Data Transfer Protocol

class PDTP:

    """
    This is a class to create a Parasitic Data Transfer Protocol(PDTP).

    This protocol has following structure:

    0 Communication Type (byte 0):
        1 byte,
        0 respond
        1 transmit a message
        2 transmit a file (the first packet send the file name)
        3 ask a message, transmit the format of response as a message
        4 ask a file, transmit the file name as a message
        255 error
    1 Communication Code (byte 1):
        1 byte,
        Type 0:
            0 respond the check message of recieved a message (for recieved message is of Type 1 or 2)
            1 respond a message (for recieved message is of Type 3)
            2 respond a file if it exists (for recieved message is of Type 4, the first packet send the check message)
            3 respond a fail message if the asked file does not exist or larger than 65535 * 32768 (for recieved message is of Type 4)
        Type 1:
            0 text message
        Type 2:
            0 default
            >0 a large data which size is larger than 65535 * 32768
               this number means the total parts need to be received
        Type 3:
            0 ask text message
        Type 4:
            0 default
    2 Filler (byte 2, 3):
        2 bytes, random seed between 0 to 65535.
    3 Total Number of Blocks (byte 4, 5):
        2 bytes, limit size for each block is 32768 bytes.
    4 Serial Number of Block (byte 6, 7):
        2 bytes
    5 Total Length of PDTP (byte 8, 9):
        2 bytes
    6 Checksum (byte 10, 11):
        2 bytes, its rule of calculation is 0xffff - Sum(0 + 1, 2, 3, 4, 5, 7[0:2], 7[2:4], 8[0:2], 8[2:4]).
        The Sum(0, 1, 2, 3, 4, 5, 7, 8) is defined as the sum of 0, 1, 2, 3, 4, 5, 7, 8.
        If the result has overflow digit D, then Sum = Sum + D.
    7 Source Address (byte 12, 13, 14, 15):
        4 bytes, source address has the structure (0~255).(0~255).(0~255).(0~255)
    8 Destination Address (byte 16, 17, 18, 19):
        4 bytes, destination address has the structure (0~255).(0~255).(0~255).(0~255)
    """

    def __init__(self):
        self.__ICMP_header = struct.pack("!BBHHH", 0, 0, 0, 0, 0)
        self.__is_PDTP = True

        self.initialise()

    def initialise(self, type: int = None, code: int = None, src_addr: str = None, dst_addr: str = None, msg = None):
        self.__msg = b'' if msg is None else msg

        self.__type = 0 if type is None else type # byte 0, pos 0
        self.__code = 0 if code is None else code # byte 1, pos 1
        self.__src_addr = "0.0.0.0" if src_addr is None else src_addr # byte 12, 13, 14, 15, pos 7, 8, 9, 10
        self.__dst_addr = "0.0.0.0" if dst_addr is None else dst_addr # byte 16, 17, 18, 19, pos 11, 12, 13, 14
        self.msg_control("reset")

    def msg_control(self, type: str):
        if type == "forward":
            self.__block_sn += 1
            if self.__block_sn < self.__num_block:
                self.__send_msg = self.__msg_blocks[self.__block_sn]
            elif self.__block_sn > self.__num_block:
                self.__block_sn -= 1
                raise AttributeError("Serial number of block cannot greater than the total number of blocks.")
            else:
                self.__send_msg = b''
        if type == "reset":
            self.__block_sn = 0 # byte 6, 7, pos 4
            self.calculate_msg()
        self.filler_renew()

    def calculate_msg(self):
        self.__code_blocks = [[],]
        self.__msg = self.__msg.encode() if isinstance(self.__msg, str) else self.__msg
        self.__msg_blocks = [self.__msg[m * 32768: (m + 1) * 32768] for m in range((len(self.__msg) >> 15) + 1)]
        while b'' in self.__msg_blocks and len(self.__msg_blocks) > 1:
            self.__msg_blocks.remove(b'')
        if len(self.__msg_blocks) > 65535:
            if self.__type == 2:
                self.__code_blocks = [self.__msg_blocks[m * 65535, (m + 1) * 65535] for m in range((len(self.__msg_blocks) // 65535) + 1)]
                while list() in self.__code_blocks:
                    self.__code_blocks.remove(list())
                self.__code = len(self.__code_blocks)
            elif self.__type == 0:
                self.__code = 3
                self.__send_msg = "Asked file is too large to transfering.".encode()
                return
            else:
                self.__type = 255
                return
        self.__send_msg = self.__msg_blocks[self.__block_sn]
        if self.__type == 2:
            self.__num_block = len(self.__msg_blocks) if self.__code == 0 else len(self.__code_blocks[-1]) # byte 4, 5, pos 3
        else:
            self.__num_block = len(self.__msg_blocks) # byte 4, 5, pos 3

    def filler_renew(self):
        self.__filler = random.randint(0, 65535) # byte 2, 3, pos 2
        self.calculate_PDTP_header()
        
    def calculate_PDTP_header(self):
        header_data = [0] * 15
        model_PDTP_header = struct.pack("!BBHHHHHBBBBBBBB", *header_data)

        self.__total_len = len(self.__send_msg) + len(model_PDTP_header) # byte 8, 9, pos 5

        header_data[0] = self.__type
        header_data[1] = self.__code
        header_data[2] = self.__filler
        header_data[3] = self.__num_block
        header_data[4] = self.__block_sn
        header_data[5] = self.__total_len
        header_data[6] = 0
        src_addr_blocks = [int(item) for item in self.__src_addr.split('.')]
        header_data[7: 11] = src_addr_blocks
        dst_addr_blocks = [int(item) for item in self.__dst_addr.split('.')]
        header_data[11: 15] = dst_addr_blocks
        self.__PDTP_header = struct.pack("!BBHHHHHBBBBBBBB", *header_data)
        checksum = struct.unpack("!H", self.calculate_checksum())[0] # byte 10, 11, pos 6
        header_data[6] = checksum
        self.__PDTP_header = struct.pack("!BBHHHHHBBBBBBBB", *header_data)
        self.__packet = self.__ICMP_header + self.__PDTP_header + self.__send_msg

    def calculate_checksum(self):
        header = self.PDTP_header
        header_blocks = [header[2 * idx: 2 * (idx + 1)] for idx in range(len(header) >> 1)]
        header_nums = [struct.unpack("!H", block)[0] for block in header_blocks]

        checksum = sum(header_nums)
        carry = checksum >> 16

        while carry:
            checksum = (checksum & 0xffff) + carry
            carry = checksum >> 16

        checksum = ~checksum & 0xffff

        checksum = struct.pack("!H", checksum)

        return checksum
    
    def packet_analyser(self, packet):
        if len(packet) >= 48:
            ICMP_header = packet[20: 28]
            if ICMP_header == self.__ICMP_header:
                self.__PDTP_header = packet[28: 48]
                header_data = struct.unpack("!BBHHHHHBBBBBBBB", self.__PDTP_header)
                PDTP_packet = packet[28:]
                if len(PDTP_packet) == header_data[5]:
                    if self.calculate_checksum() == b'\x00\x00':
                        self.__type = header_data[0]
                        self.__code = header_data[1]
                        self.__num_block = header_data[3]
                        self.__block_sn = header_data[4]
                        self.__src_addr = '.'.join([str(digit) for digit in header_data[7: 11]])
                        self.__dst_addr = '.'.join([str(digit) for digit in header_data[11: 15]])
                        self.__send_msg = packet[48:]
                        self.__is_PDTP = True
                        return
                    
        self.__is_PDTP = False
    
    @property
    def is_PDTP(self):
        return self.__is_PDTP

    @property
    def type(self):
        return self.__type
    
    @type.setter
    def type(self, value: int):
        if isinstance(value, int):
            self.__type = value
            self.filler_renew()
        else:
            raise ValueError("Input type is not an integer.")
        
    @property
    def code(self):
        return self.__code
    
    @code.setter
    def code(self, value: int):
        if isinstance(value, int):
            self.__code = value
            self.filler_renew()
        else:
            raise ValueError("Input code is not an integer.")
        
    @property
    def num_block(self):
        return self.__num_block
    
    @property
    def block_sn(self):
        return self.__block_sn
        
    @property
    def src_addr(self):
        return self.__src_addr
    
    @src_addr.setter
    def src_addr(self, value: str):
        if isinstance(value, str):
            src_blocks = value.split('.')
            judge = (len(src_blocks) == 4)
            for block in src_blocks:
                judge = judge and (0 <= int(block) <= 255)
            if judge:
                self.__src_addr = value
                self.filler_renew()
            else:
                raise ValueError("Input source address has wrong format.")
        else:
            raise ValueError("Input source address is not a string.")
        
    @property
    def dst_addr(self):
        return self.__dst_addr
    
    @dst_addr.setter
    def dst_addr(self, value: str):
        if isinstance(value, str):
            dst_blocks = value.split('.')
            judge = (len(dst_blocks) == 4)
            for block in dst_blocks:
                judge = judge and (0 <= int(block) <= 255)
            if judge:
                self.__dst_addr = value
                self.filler_renew()
            else:
                raise ValueError("Input destination address has wrong format.")
        else:
            raise ValueError("Input destination address is not a string.")

    @property
    def msg(self):
        return self.__msg
    
    @msg.setter
    def msg(self, value):
        if isinstance(value, bytes) or isinstance(value, str):
            self.__msg = value
            self.msg_control("reset")
        else:
            raise ValueError("Input value is not a bytes.")

    @msg.deleter
    def msg(self):
        self.__msg = b''
        self.msg_control("reset")

    @property
    def send_msg(self):
        return self.__send_msg

    @property
    def PDTP_header(self):
        return self.__PDTP_header

    @property
    def packet(self):
        return self.__packet
    
    @packet.setter
    def packet(self, value: bytes):
        if isinstance(value, bytes):
            self.packet_analyser(value)
            self.__packet = value
        else:
            raise ValueError("Input packet is not a bytes.")

    @packet.deleter
    def packet(self):
        self.initialise()

class PDTP_SEND(PDTP):

    """
    This is an inheritance class to create a PDTP sender.

    This class shall use following entry:

    Communication Type (int):
        1 byte,
        0 respond
        1 transmit a message
        2 transmit a file (the first packet send the file name)
        3 ask a message, transmit the format of response as a message
        4 ask a file, transmit the file name as a message
    Communication Code (int):
        1 byte,
        Type 0:
            0 respond the check message of recieved a message (for recieved message is of Type 1 or 2)
            1 respond a message (for recieved message is of Type 3)
            2 respond a file if it exists (for recieved message is of Type 4, the first packet send the check message)
            3 respond a fail message if the asked file does not exist or larger than 65535 * 32768 (for recieved message is of Type 4)
        Type 1:
            0 text message
        Type 2:
            0 default
            >0 a large data which is larger than 65535 * 32768
               this number means the total parts need to be received
        Type 3:
            0 ask text message
        Type 4:
            0 default
    Source Address (str):
        4 bytes, source address has the structure (0~255).(0~255).(0~255).(0~255)
    Destination Address (str):
        4 bytes, destination address has the structure (0~255).(0~255).(0~255).(0~255)
    Message (bytes):
        The message would like to transfer.
    """

    def __init__(self, type: int, code: int, src_addr: str, dst_addr: str, msg):
        super().__init__()
        self.initialise(type, code, src_addr, dst_addr, msg)

class PDTP_RECV(PDTP):

    """
    This is an inheritance class to create a PDTP receiver.
    Aim to analyse the packet and get the information.

    This class shall use following entry:

    Packet (bytes):
        The packet were received.
    """

    def __init__(self, packet: bytes):
        super().__init__()
        self.packet = packet