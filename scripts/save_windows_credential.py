#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写入 ecloud-agent 到 Windows 凭据管理器。"""

import json
import ctypes
from ctypes import wintypes

TARGET_NAME = "ecloud-agent"
PAYLOAD = {
    "ECLOUD_AK": "WVG770HRR2GXK4CDOXPE",
    "ECLOUD_SK": "0FBGQ5SFbSLx6PRurKf85Weo7dXyY8rCfX4uMMvT",
    "ECLOUD_PROJECT_NAME": "CIDC-RP-12",
    "ECLOUD_PROJECT_ID": "0c041f0a3582abcd2fd2c01cc6c3ad5c",
    "ECLOUD_DOMAIN_ID": "0c041f0a3582abcd2fd2c01cc6c3ad5c",
    "ECLOUD_IAM_HOST": "iam.cidc-rp-12.joint.cmecloud.cn",
    "ECLOUD_LTS_HOST": "lts.cidc-rp-12.joint.cmecloud.cn"
}

CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2

class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

class CREDENTIALW(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def main():
    text = json.dumps(PAYLOAD, ensure_ascii=False)
    blob = text.encode("utf-16-le")
    blob_buffer = (ctypes.c_byte * len(blob)).from_buffer_copy(blob)

    cred = CREDENTIALW()
    cred.Flags = 0
    cred.Type = CRED_TYPE_GENERIC
    cred.TargetName = TARGET_NAME
    cred.Comment = "ecloud-agent credentials"
    cred.CredentialBlobSize = len(blob)
    cred.CredentialBlob = ctypes.cast(blob_buffer, ctypes.POINTER(ctypes.c_byte))
    cred.Persist = CRED_PERSIST_LOCAL_MACHINE
    cred.AttributeCount = 0
    cred.Attributes = None
    cred.TargetAlias = None
    cred.UserName = "ecloud-agent"

    advapi32 = ctypes.WinDLL("Advapi32.dll")
    CredWriteW = advapi32.CredWriteW
    CredWriteW.argtypes = [ctypes.POINTER(CREDENTIALW), wintypes.DWORD]
    CredWriteW.restype = wintypes.BOOL

    ok = CredWriteW(ctypes.byref(cred), 0)
    if not ok:
        raise ctypes.WinError()

    print(f"OK: saved Windows credential target={TARGET_NAME}")


if __name__ == "__main__":
    main()
