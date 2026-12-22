# NVIDIA DLSS (plugin 8.9.0 for UE 5.8) and Reflex

- **DLSS / DLAA:** NVIDIA's own plugin, https://developer.nvidia.com/rtx/dlss/get-started (`2026.10.16_ue5.8_dlss4.5plugin_v8.9.0.zip`, 1.17 GB, NGX 310.9.16).
- **Licence:** NVIDIA RTX SDKs License (`Plugins/DLSS/Source/ThirdParty/NGX/LICENSE.txt` in the zip). In short:
  - using the SDK means accepting the licence; only an adult can do that, for themselves;
  - the files may be passed on inside a finished application in object code, never as a stand-alone product. A source repository is not covered, so **nothing of it is in git** (`Plugins/NVIDIA/` is ignored);
  - it runs on NVIDIA GPUs only: the game falls back to TSR elsewhere;
  - NVIDIA must be told before a commercial release (https://developer.nvidia.com/sw-notification), and the attribution rules of the licence apply then.
- **Install:** `Tools/Setup/install_dlss.ps1` downloads the zip, opens the licence, asks for ACCEPT and unpacks `DLSS` and `StreamlineNGXCommon`.
- **Not used:** Ray Reconstruction, Frame Generation, NIS, Streamline Reflex.
- **Reflex:** the `Reflex` plugin that ships with Unreal Engine 5.8 (Epic's EULA covers it); nothing to install.
