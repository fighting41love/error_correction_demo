/**
 * 中文错别字纠正系统 - 前端逻辑
 */
(function () {
    "use strict";

    // DOM 元素
    const fileInput = document.getElementById("fileInput");
    const fileName = document.getElementById("fileName");
    const checkBtn = document.getElementById("checkBtn");
    const clearBtn = document.getElementById("clearBtn");
    const demoBtn = document.getElementById("demoBtn");
    const textDisplay = document.getElementById("textDisplay");
    const charCount = document.getElementById("charCount");
    const resultCount = document.getElementById("resultCount");
    const resultsPlaceholder = document.getElementById("resultsPlaceholder");
    const resultsLoading = document.getElementById("resultsLoading");
    const resultsList = document.getElementById("resultsList");

    // 当前状态
    let currentText = "";
    let currentCorrections = [];

    // 示例文本（包含各种错别字）
    const DEMO_TEXT = `关于本次项目的总结报告

各位同事大家好，以下是本季度的工作总结。

在过去的三个月里，我们团队一如继往地努力工作，再接再励，取得了不错的成绩。虽然过程中遇到了不少困难，但我们并没有走头无路，而是迫不急待地寻找解决方案。

在产品开发方面，我们按步就班地推进了新功能的上线。开发团队的同事们默默无蚊地付出，她安静的看书学习新技术，确保代码质量。测试团队跑的很快完成了所有用例的验收。

在市场推广方面，团队谈笑风声地完成了多次客户演示。虽然竞争激烈，但我们甘败下风的情况很少发生，因为我们的产品确实有竞争力。

展望下一季度，我们相信随着人才倍出的新成员加入，团队实力会进一步增强。我们绝不会食不裹腹——公司的发展前景一片光明。

大约有五十人左右参与了本次项目，每个人都贡献了自己的力量。

让我们继续努力，共创世外桃园般的工作环境！

此致
敬礼`;

    // ======== 工具函数 ========

    function updateCharCount() {
        const text = textDisplay.innerText || "";
        charCount.textContent = `${text.length} 字`;
        checkBtn.disabled = text.trim().length === 0;
    }

    function showPanel(name) {
        resultsPlaceholder.style.display = name === "placeholder" ? "" : "none";
        resultsLoading.style.display = name === "loading" ? "" : "none";
        resultsList.style.display = name === "results" ? "" : "none";
    }

    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    // ======== 文件上传 ========

    fileInput.addEventListener("change", async function () {
        const file = this.files[0];
        if (!file) return;

        fileName.textContent = file.name;

        const formData = new FormData();
        formData.append("file", file);

        try {
            checkBtn.disabled = true;
            textDisplay.textContent = "正在解析文件...";

            const resp = await fetch("/api/upload", {
                method: "POST",
                body: formData,
            });

            const data = await resp.json();

            if (!resp.ok) {
                alert(data.error || "上传失败");
                textDisplay.textContent = "";
                return;
            }

            currentText = data.text;
            textDisplay.textContent = currentText;
            updateCharCount();
            showPanel("placeholder");
            resultCount.textContent = "";
            currentCorrections = [];
        } catch (err) {
            alert("上传出错: " + err.message);
            textDisplay.textContent = "";
        }

        // 重置 input 以便重复上传同一文件
        this.value = "";
    });

    // ======== 文本编辑监听 ========

    textDisplay.addEventListener("input", function () {
        updateCharCount();
    });

    // ======== 开始检测 ========

    checkBtn.addEventListener("click", async function () {
        const text = textDisplay.innerText || "";
        if (!text.trim()) return;

        currentText = text;
        showPanel("loading");
        checkBtn.disabled = true;
        resultCount.textContent = "";

        try {
            const resp = await fetch("/api/check", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: currentText }),
            });

            const data = await resp.json();

            if (!resp.ok) {
                alert(data.error || "检测失败");
                showPanel("placeholder");
                checkBtn.disabled = false;
                return;
            }

            currentCorrections = data.corrections;
            renderResults(data.corrections, data.total);
            highlightText(currentText, data.corrections);
        } catch (err) {
            alert("检测出错: " + err.message);
            showPanel("placeholder");
        }

        checkBtn.disabled = false;
    });

    // ======== 渲染结果列表 ========

    function renderResults(corrections, total) {
        if (total === 0) {
            resultsList.innerHTML = `
                <div class="results-summary no-error">
                    未发现错别字，文本内容正确。
                </div>`;
            resultCount.textContent = "";
            showPanel("results");
            return;
        }

        resultCount.textContent = `发现 ${total} 处错误`;

        let html = `
            <div class="results-summary">
                共发现 <span class="count">${total}</span> 处疑似错误
            </div>`;

        corrections.forEach(function (item, idx) {
            html += `
                <div class="result-item" data-index="${idx}">
                    <div class="result-item-header">
                        <span class="result-index">${idx + 1}</span>
                        <span class="result-type">${escapeHtml(item.type)}</span>
                    </div>
                    <div class="result-item-body">
                        <div class="result-row">
                            <span class="result-label">原文:</span>
                            <span class="result-value">
                                <span class="result-original">${escapeHtml(item.original)}</span>
                                <span class="result-arrow">&rarr;</span>
                                <span class="result-suggestion">${escapeHtml(item.suggestion)}</span>
                            </span>
                        </div>
                        <div class="result-row">
                            <span class="result-label">说明:</span>
                            <span class="result-value result-explanation">${escapeHtml(item.explanation)}</span>
                        </div>
                    </div>
                </div>`;
        });

        resultsList.innerHTML = html;
        showPanel("results");

        // 点击结果项高亮对应文本
        resultsList.querySelectorAll(".result-item").forEach(function (el) {
            el.addEventListener("click", function () {
                const index = parseInt(this.dataset.index, 10);
                highlightActive(index);
            });
        });
    }

    // ======== 高亮文本中的错别字 ========

    function highlightText(text, corrections) {
        if (!corrections || corrections.length === 0) {
            textDisplay.textContent = text;
            return;
        }

        // 按 offset 降序排列以便从后往前替换
        const sorted = corrections.slice().sort(function (a, b) {
            return a.offset - b.offset;
        });

        let result = "";
        let lastEnd = 0;

        sorted.forEach(function (item, idx) {
            // 添加错误前的普通文本
            if (item.offset > lastEnd) {
                result += escapeHtml(text.slice(lastEnd, item.offset));
            }
            // 添加高亮标记
            result += `<span class="typo-highlight" data-index="${idx}" title="${escapeHtml(item.type)}: ${escapeHtml(item.original)} → ${escapeHtml(item.suggestion)}">${escapeHtml(text.slice(item.offset, item.offset + item.length))}</span>`;
            lastEnd = item.offset + item.length;
        });

        // 添加剩余文本
        if (lastEnd < text.length) {
            result += escapeHtml(text.slice(lastEnd));
        }

        textDisplay.innerHTML = result;

        // 点击高亮文本时联动右侧结果
        textDisplay.querySelectorAll(".typo-highlight").forEach(function (el) {
            el.addEventListener("click", function (e) {
                e.stopPropagation();
                const index = parseInt(this.dataset.index, 10);
                highlightActive(index);
            });
        });
    }

    // ======== 联动高亮 ========

    function highlightActive(index) {
        // 高亮文本标记
        textDisplay.querySelectorAll(".typo-highlight").forEach(function (el) {
            el.classList.toggle("active", parseInt(el.dataset.index, 10) === index);
        });

        // 高亮结果项
        resultsList.querySelectorAll(".result-item").forEach(function (el) {
            el.classList.toggle("active", parseInt(el.dataset.index, 10) === index);
        });

        // 滚动到可见区域
        const activeHighlight = textDisplay.querySelector(".typo-highlight.active");
        if (activeHighlight) {
            activeHighlight.scrollIntoView({ behavior: "smooth", block: "center" });
        }

        const activeResult = resultsList.querySelector(".result-item.active");
        if (activeResult) {
            activeResult.scrollIntoView({ behavior: "smooth", block: "center" });
        }
    }

    // ======== 清空 ========

    clearBtn.addEventListener("click", function () {
        textDisplay.textContent = "";
        currentText = "";
        currentCorrections = [];
        fileName.textContent = "";
        resultCount.textContent = "";
        updateCharCount();
        showPanel("placeholder");
    });

    // ======== 加载示例 ========

    demoBtn.addEventListener("click", function () {
        currentText = DEMO_TEXT;
        textDisplay.textContent = DEMO_TEXT;
        fileName.textContent = "示例文本";
        updateCharCount();
        showPanel("placeholder");
        resultCount.textContent = "";
        currentCorrections = [];
    });

    // ======== 初始化 ========

    updateCharCount();
})();
