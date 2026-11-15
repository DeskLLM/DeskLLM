# Third-party notices

DeskLLM itself is licensed under the [GNU General Public License v3.0](LICENSE).

The DeskLLM installer bundles the open source components listed below. Each one stays under its own license. Where a license asks for its text to travel with every copy, that text is reproduced at the end of this file.

## Bundled in the installer

| Component | Version | License | Project |
|---|---|---|---|
| Python | 3.11.9 | PSF License 2.0 | https://www.python.org |
| PyQt5 | 5.15.11 | GPL-3.0 | https://www.riverbankcomputing.com/software/pyqt/ |
| Qt | 5.15.2 | LGPL-3.0 | https://www.qt.io |
| PyQt5-sip | 12.17.2 | BSD-2-Clause | https://www.riverbankcomputing.com/software/sip/ |
| llama-cpp-python (includes llama.cpp and ggml) | 0.3.36 | MIT | https://github.com/abetlen/llama-cpp-python |
| Vulkan loader (vulkan-1.dll) | | Apache-2.0 | https://github.com/KhronosGroup/Vulkan-Loader |
| NumPy | 2.4.6 | BSD-3-Clause and others | https://numpy.org |
| Vosk | 0.3.45 | Apache-2.0 | https://alphacephei.com/vosk/ |
| sounddevice | 0.5.3 | MIT | https://github.com/spatialaudio/python-sounddevice |
| PortAudio (bundled with sounddevice) | | MIT | https://www.portaudio.com |
| CFFI | 2.1.1 | MIT | https://github.com/python-cffi/cffi |
| pypdf | 6.8.0 | BSD-3-Clause | https://github.com/py-pdf/pypdf |
| python-docx | 1.2.0 | MIT | https://github.com/python-openxml/python-docx |
| lxml | 6.0.2 | BSD-3-Clause | https://lxml.de |
| psutil | 7.2.2 | BSD-3-Clause | https://github.com/giampaolo/psutil |
| nvidia-ml-py | 13.610.43 | BSD | https://pypi.org/project/nvidia-ml-py/ |
| pywin32 | 311 | PSF License | https://github.com/mhammond/pywin32 |
| Jinja2 | 3.1.6 | BSD-3-Clause | https://palletsprojects.com/p/jinja/ |
| MarkupSafe | 3.0.4 | BSD-3-Clause | https://palletsprojects.com/p/markupsafe/ |
| diskcache | 5.6.3 | Apache-2.0 | https://github.com/grantjenks/python-diskcache |
| typing_extensions | 4.15.0 | PSF-2.0 | https://github.com/python/typing_extensions |
| requests | 2.34.2 | Apache-2.0 | https://requests.readthedocs.io |
| urllib3 | 2.8.0 | MIT | https://github.com/urllib3/urllib3 |
| idna | 3.20 | BSD-3-Clause | https://github.com/kjd/idna |
| charset-normalizer | 3.5.2 | MIT | https://github.com/jawah/charset_normalizer |
| certifi | 2026.10.23 | MPL-2.0 | https://github.com/certifi/python-certifi |
| tqdm | 4.70.1 | MPL-2.0 and MIT | https://github.com/tqdm/tqdm |
| colorama | 0.4.6 | BSD-3-Clause | https://github.com/tartley/colorama |
| srt | 3.5.3 | MIT | https://github.com/cdown/srt |
| Microsoft Visual C++ Runtime | | Microsoft Visual C++ Redistributable license | https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist |
| PyInstaller bootloader | 6.20.0 | GPL-2.0-or-later with the PyInstaller exception | https://pyinstaller.org |
| Lucide icons | | ISC (some icons MIT, from Feather) | https://lucide.dev |

The Python runtime includes OpenSSL, libffi, SQLite, Expat, bzip2 and XZ Utils. Their notices are part of the [Python license](https://docs.python.org/3.11/license.html).

Qt is used as separate, dynamically linked libraries (the DLLs under `_internal\PyQt5\Qt5\bin`), so it can be replaced with another build of Qt 5.15. The Qt source code is available at https://download.qt.io.

## Downloaded only when you choose them

The installer and the app can download these parts directly from their publishers. They are not part of the installer file.

| Component | License | Source |
|---|---|---|
| NVIDIA CUDA engine: llama-cpp-python CUDA build | MIT | https://github.com/abetlen/llama-cpp-python |
| NVIDIA CUDA engine: cuBLAS and CUDA runtime libraries | NVIDIA CUDA Toolkit End User License Agreement | https://docs.nvidia.com/cuda/eula/ |
| Vosk speech models (`vosk-model-small-tr-0.3`, `vosk-model-small-en-us-0.15`) | Apache-2.0 | https://alphacephei.com/vosk/models |
| EmbeddingGemma 300M (document search) | Gemma Terms of Use | https://ai.google.dev/gemma/terms |
| AI models from the Model Library | Each model's own license, shown on its Hugging Face page | https://huggingface.co |

## Trademarks

The company logos shown next to model names come from [Simple Icons](https://simpleicons.org) (CC0-1.0). They are trademarks of their owners and are shown only to identify who made each model. Their use does not mean that any of these companies endorses DeskLLM.

## License texts

### Lucide

```
ISC License

Copyright (c) 2026 Lucide Icons and Contributors

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
```

Some Lucide icons are derived from the Feather project:

```
The MIT License (MIT)

Copyright (c) 2013-present Cole Bemis

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### llama.cpp and llama-cpp-python

Both projects are under the MIT License; the full text is in their repositories ([llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE), [llama-cpp-python](https://github.com/abetlen/llama-cpp-python/blob/main/LICENSE.md)).

### Other components

The full license texts of the other components are in their project repositories linked in the tables above.
