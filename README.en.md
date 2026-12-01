<p align="center">
  <img src="assets/deskllm.png" alt="DeskLLM logo" width="120">
</p>

<h1 align="center">DeskLLM</h1>

<p align="center">
  <strong>Run AI models on your own computer. No account, no subscription, and your chats stay with you.</strong>
</p>

<p align="center">
  Windows 10/11 · English and Turkish interface · 0.9 Beta
</p>

<p align="center">
  <a href="README.md">Türkçe</a> · <strong>English</strong>
</p>

---

DeskLLM is a desktop app for chatting with local AI models. It checks your hardware, recommends models that suit it, and downloads them in one click. Once a model is downloaded, you can chat with it without an internet connection.

You don't need terminal commands, a Python install or an API key. Run the installer, pick a model and start typing.

![DeskLLM chat screen showing an answer with a table and code](docs/screenshots/chat.png)

## What it does

**Model Library**
- Browse more than 200 models on one screen
- Get recommendations based on your graphics card, memory and processor
- Download from Hugging Face in one click and resume interrupted downloads
- Open your own `.gguf` files or work with Ollama
- See everything you downloaded, with sizes, on the Storage page and delete what you don't need

![Model Library with recommendations for the computer](docs/screenshots/library.png)

**Chat**
- Watch answers appear as they are written
- Turn thinking mode on or off with the brain button on models that support it
- Continue automatically when an answer reaches its limit
- Code highlighting and copying, tables and math formulas
- Edit messages, regenerate answers and search your chats
- Save chats automatically

**Files and images**
- Chat with PDF, Word, text and code files
- See which part of a document an answer is based on
- Talk about images with vision models

**Voice**
- Dictate with the microphone: it works out which language you speak, stops by itself when you go quiet and runs offline
- Have answers read aloud with Windows' built-in voices

**Hardware**
- Place the model automatically on the graphics card, on the card and processor together, or on the processor alone
- Choose yourself where the model runs
- Watch CPU, RAM, GPU and VRAM use live

![Model settings: where the model runs and answer length](docs/screenshots/settings.png)

**Interface**
- Dark and light themes
- A guided tour that walks you through the app on first launch
- English and Turkish interface
- Errors appear inside the app as plain-language notices instead of technical codes

<p align="center">
  <img src="docs/screenshots/home.png" alt="Welcome screen in the dark theme" width="49%">
  <img src="docs/screenshots/home-light.png" alt="Welcome screen in the light theme" width="49%">
</p>

## System requirements

| | Minimum | Recommended |
|---|---|---|
| Operating system | Windows 10, 64-bit | Windows 11 |
| Memory (RAM) | 8 GB | 16 GB or more |
| Graphics card | Not required, models also run on the processor | An NVIDIA RTX or Vulkan-capable card with at least 6 GB of memory |
| Disk | About 250 MB for the app, 2–20 GB per model | SSD |

The CUDA engine needs NVIDIA driver 580 or newer. With an older driver, the app runs on Vulkan.

## Installation

1. Download `DeskLLM-Setup-0.9.1.exe` from the [Releases](https://github.com/DeskLLM/DeskLLM/releases) page (50 MB).
2. Run the file. It does not need administrator rights.
3. Tick the optional parts you want and finish the setup.

The app, Python and the Vulkan engine are all inside the installer, so there is nothing else to install.

| Optional part | What it does | Download |
|---|---|---|
| NVIDIA CUDA engine | Higher speed on compatible RTX cards | 620 MB |
| Speech recognition (Whisper, any language) | Dictation with the microphone, on the graphics card when there is one | Turbo 547 MB or Small 181 MB |
| Search documents by meaning | More accurate answers from your files | 330 MB |
| Starter model (Gemma 4 E4B) | Start chatting right after setup | 5.4 GB |

You can download most of the parts you skip later from inside the app. The CUDA engine requires running the installer again.

> **Windows warning:** The installer is not digitally signed yet, so Windows may show an "unknown publisher" warning. To continue, choose **More info → Run anyway**.

## Getting started

1. Open DeskLLM. On first launch, a short guided tour shows you around the screen.
2. Go to **Recommended Models** and download a model that suits your computer.
3. Select the model and type your message.

![Guided tour: the step that explains the message box](docs/screenshots/tour.png)

How large a model you can run depends on your graphics card memory and RAM. The fit labels in the Model Library help you choose, but they are estimates based on file size and memory.

You can start the tour again later from **Settings → App Settings → Start Tour**.

## Graphics card support

| Hardware | Engine | Status |
|---|---|---|
| NVIDIA RTX 30 series | CUDA or Vulkan | ✅ Works on an RTX 3070 |
| NVIDIA RTX 40 series | CUDA or Vulkan | Supported, not tested on a real card |
| NVIDIA RTX 50 series | CUDA or Vulkan | Experimental, not tested on a real card |
| AMD Radeon | Vulkan | ✅ Works on an RX 7600 |
| Intel | Vulkan | Experimental, not tested on a real card |
| No graphics card | Processor | Works, but slower |

If CUDA can't be used, the app continues with Vulkan automatically. If Vulkan isn't available either, the model runs on the processor.

For comparison, these speeds were measured with an RTX 3070 and the Gemma 4 12B model:

| Engine | Speed |
|---|---|
| CUDA | 12.8 tokens/s |
| Vulkan | 6.4 tokens/s |
| Processor | 3.3 tokens/s |

Results vary with the model, hardware and settings.

## Privacy

- Your chats, documents and settings stay on your computer.
- No account is required and no usage data is collected.
- The internet is used only to download models and optional parts, to fetch model information in the library, and to check for a new version at most once a day.
- The version check only asks GitHub "what is the latest release?" and sends nothing about your computer. You can turn it off in **Settings → App Settings**.

Your data is kept in the folder where the app is installed:

| Folder | Contents |
|---|---|
| `chats/` | Chats, settings, attached images |
| `models/` | Downloaded models, voice and search models |

When you uninstall the app, it asks whether to delete this data.

## FAQ

**Is it free?**
Yes. DeskLLM is free and open source. The models you download are free too, but each model has its own license (for example the Gemma or Llama license). You can find it on the model's Hugging Face page.

**Do I need the internet?**
Only to download models and optional parts. Once a model is downloaded, you can chat offline.

**Which model should I pick?**
If you're not sure, pick a model marked as a good fit on the **Recommended Models** screen. Gemma 4 E4B is a good start: it is 5.4 GB, runs on most computers and understands images too.

**How is it different from ChatGPT?**
The models in DeskLLM run on your computer: they are free, work offline, and what you type never leaves your machine. On the other hand, models that run on a home computer are smaller than large cloud models. They can do worse on hard questions, and their speed depends on your hardware.

**How much space do models take?**
Small models take 2–3 GB, mid-size models 5–10 GB, and large models 20 GB or more. You can see and delete what you downloaded on the **Settings → Storage** page.

**Can I use Ollama or my own model?**
Yes. You can open any `.gguf` file on your computer from **Settings → Model Settings**, or connect to a running Ollama server.

## Running from source

Python 3.11 is required.

```bash
git clone https://github.com/DeskLLM/DeskLLM.git
cd DeskLLM
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python DeskLLM.py
```

`pip` may try to compile `llama-cpp-python`. To install the prebuilt Vulkan version:

```bash
pip install llama-cpp-python --force-reinstall --no-cache-dir --only-binary :all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/vulkan
```

To build the installer yourself, you also need Inno Setup 6.6 or newer:

```powershell
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```

## Known limitations

- Only a Windows version is available for now.
- The installer is unsigned, so Windows may show a warning.
- Intel and RTX 50 support have not been tested on real cards yet.
- Vision models have not been fully tested in the Vulkan and CUDA installs.

## Roadmap

- [ ] Export chats (Markdown, PDF)
- [ ] Write your own system instructions
- [ ] More interface languages (through community translations)
- [ ] Digitally signed installer
- [ ] Full Windows release
- [ ] Linux version
- [ ] macOS version

## Feedback

DeskLLM is a one-person project in beta. If you find a bug or have an idea, please open an [issue](https://github.com/DeskLLM/DeskLLM/issues).

When reporting a bug, adding the output of **Settings → About → Copy Version Info** makes the problem much easier to find.

## Acknowledgements

DeskLLM is built on these open source projects: [llama.cpp](https://github.com/ggml-org/llama.cpp), [llama-cpp-python](https://github.com/abetlen/llama-cpp-python), [Qt for Python (PySide6)](https://www.qt.io/qt-for-python), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Lucide](https://lucide.dev) and [Simple Icons](https://simpleicons.org).

## License

This project is distributed under the [GPL-3.0](LICENSE) license. The licenses of the other open source components bundled in the installer are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
