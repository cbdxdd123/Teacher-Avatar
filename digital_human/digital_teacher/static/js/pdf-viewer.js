// 简单的PDF查看器
// 使用pdf.js CDN库渲染PDF到canvas

class PDFViewer {
    constructor(container, pdfUrl) {
        this.container = container;
        this.pdfUrl = pdfUrl;
        this.pdfDoc = null;
        this.pageNum = 1;
        this.pageRendering = false;
        this.pageNumPending = null;
        this.scale = 1.5;
        this.canvas = null;
        this.ctx = null;
    }

    async init() {
        // 加载PDF.js
        if (typeof pdfjsLib === 'undefined') {
            const script = document.createElement('script');
            script.src = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js';
            script.onload = () => this.loadPDF();
            document.head.appendChild(script);
        } else {
            await this.loadPDF();
        }
    }

    async loadPDF() {
        try {
            const loadingTask = pdfjsLib.getDocument(this.pdfUrl);
            this.pdfDoc = await loadingTask.promise;
            
            // 创建canvas
            this.canvas = document.createElement('canvas');
            this.canvas.className = 'pdf-canvas';
            this.container.innerHTML = '';
            this.container.appendChild(this.canvas);
            this.ctx = this.canvas.getContext('2d');
            
            // 设置worker
            pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
            
            this.renderPage(this.pageNum);
        } catch (error) {
            this.container.innerHTML = `<div class="pdf-error">加载PDF失败: ${error.message}</div>`;
        }
    }

    async renderPage(num) {
        if (this.pageRendering) {
            this.pageNumPending = num;
            return;
        }
        
        this.pageRendering = true;
        
        try {
            const page = await this.pdfDoc.getPage(num);
            const viewport = page.getViewport({ scale: this.scale });
            
            this.canvas.height = viewport.height;
            this.canvas.width = viewport.width;
            
            const renderContext = {
                canvasContext: this.ctx,
                viewport: viewport
            };
            
            await page.render(renderContext).promise;
            this.pageRendering = false;
            
            if (this.pageNumPending !== null) {
                this.renderPage(this.pageNumPending);
                this.pageNumPending = null;
            }
        } catch (error) {
            this.pageRendering = false;
        }
    }
}

// Vue指令或组件
const pdfViewerDirective = {
    mounted(el, binding) {
        const url = binding.value;
        if (url) {
            const viewer = new PDFViewer(el, url);
            viewer.init();
        }
    },
    updated(el, binding) {
        if (binding.value !== binding.oldValue) {
            const viewer = new PDFViewer(el, binding.value);
            viewer.init();
        }
    }
};

window.PDFViewer = PDFViewer;
window.pdfViewerDirective = pdfViewerDirective;
