/**
 * NewsForge -- SPA Frontend Application
 *
 * Single-page application with hash-based routing.
 * Views: Dashboard, Articles, Editor, Categories
 */

(function () {
    "use strict";

    // ── API helpers ─────────────────────────────────────────────────────
    const API = "/api";

    async function apiFetch(path, opts = {}) {
        const url = API + path;
        const defaults = {
            headers: { "Content-Type": "application/json" },
        };
        const res = await fetch(url, { ...defaults, ...opts });
        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: res.statusText }));
            throw new Error(err.detail || res.statusText);
        }
        return res.json();
    }

    function apiGet(path) { return apiFetch(path); }
    function apiPost(path, body) {
        return apiFetch(path, { method: "POST", body: JSON.stringify(body) });
    }
    function apiPut(path, body) {
        return apiFetch(path, { method: "PUT", body: JSON.stringify(body) });
    }
    function apiDelete(path) {
        return apiFetch(path, { method: "DELETE" });
    }

    // ── Toast notifications ─────────────────────────────────────────────
    function showToast(message, type = "info") {
        const existing = document.querySelector(".toast");
        if (existing) existing.remove();

        const toast = document.createElement("div");
        toast.className = "toast " + type;
        toast.textContent = message;
        document.body.appendChild(toast);
        requestAnimationFrame(() => toast.classList.add("show"));
        setTimeout(() => {
            toast.classList.remove("show");
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // ── SEO helpers ─────────────────────────────────────────────────────
    function seoClass(score) {
        if (score >= 70) return "good";
        if (score >= 40) return "ok";
        return "poor";
    }

    function seoLabel(score) {
        if (score >= 70) return "Good";
        if (score >= 40) return "Needs Work";
        return "Poor";
    }

    function statusBadge(status) {
        const cls = "badge badge-" + status.replace("_", "-");
        const labels = {
            draft: "Draft",
            in_review: "In Review",
            published: "Published",
            archived: "Archived",
        };
        return '<span class="' + cls + '">' + (labels[status] || status) + "</span>";
    }

    function formatDate(iso) {
        if (!iso) return "";
        const d = new Date(iso);
        return d.toLocaleDateString("en-US", {
            year: "numeric", month: "short", day: "numeric",
        });
    }

    function escapeHtml(str) {
        if (!str) return "";
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    // ── Router ──────────────────────────────────────────────────────────
    const container = () => document.getElementById("view-container");

    const routes = {
        "/": renderDashboard,
        "/articles": renderArticles,
        "/editor": renderEditor,
        "/categories": renderCategories,
    };

    function navigateTo(hash) {
        window.location.hash = hash;
    }

    function handleRoute() {
        let hash = window.location.hash.replace("#", "") || "/";
        // Handle editor with article ID: #/editor/123
        let articleId = null;
        if (hash.startsWith("/editor/")) {
            articleId = parseInt(hash.split("/")[2], 10);
            hash = "/editor";
        }

        const routeFn = routes[hash];
        if (routeFn) {
            // Update active nav link
            document.querySelectorAll(".nav-link").forEach((el) => {
                el.classList.remove("active");
                if (el.getAttribute("href") === "#" + hash ||
                    (hash === "/editor" && el.getAttribute("data-route") === "editor")) {
                    el.classList.add("active");
                }
            });
            routeFn(articleId);
        } else {
            container().innerHTML =
                '<div class="empty-state"><h3>Page Not Found</h3></div>';
        }
    }

    window.addEventListener("hashchange", handleRoute);

    // ── Dashboard View ──────────────────────────────────────────────────
    async function renderDashboard() {
        container().innerHTML = '<div class="loading">Loading dashboard...</div>';
        try {
            const stats = await apiGet("/dashboard");
            let html = "";

            // Page header
            html += '<div class="page-header">';
            html += "<h2>Dashboard</h2>";
            html += '<p class="subtitle">Content overview and editorial metrics</p>';
            html += "</div>";

            // Stats grid
            html += '<div class="stats-grid">';
            html +=
                '<div class="stat-card"><div class="stat-value">' +
                stats.total_articles +
                '</div><div class="stat-label">Total Articles</div></div>';
            html +=
                '<div class="stat-card"><div class="stat-value">' +
                (stats.articles_by_status.published || 0) +
                '</div><div class="stat-label">Published</div></div>';
            html +=
                '<div class="stat-card"><div class="stat-value">' +
                (stats.articles_by_status.draft || 0) +
                '</div><div class="stat-label">Drafts</div></div>';
            html +=
                '<div class="stat-card"><div class="stat-value">' +
                stats.total_views.toLocaleString() +
                '</div><div class="stat-label">Total Views</div></div>';
            html += "</div>";

            // Status breakdown mini cards
            html += '<div class="stats-grid">';
            html +=
                '<div class="stat-card" style="border-top-color:var(--color-review)">' +
                '<div class="stat-value">' +
                (stats.articles_by_status.in_review || 0) +
                '</div><div class="stat-label">In Review</div></div>';
            html +=
                '<div class="stat-card" style="border-top-color:var(--color-archived)">' +
                '<div class="stat-value">' +
                (stats.articles_by_status.archived || 0) +
                '</div><div class="stat-label">Archived</div></div>';
            html +=
                '<div class="stat-card" style="border-top-color:var(--color-info)">' +
                '<div class="stat-value">' +
                stats.total_authors +
                '</div><div class="stat-label">Authors</div></div>';
            html +=
                '<div class="stat-card" style="border-top-color:var(--color-success)">' +
                '<div class="stat-value">' +
                stats.total_categories +
                '</div><div class="stat-label">Categories</div></div>';
            html += "</div>";

            // Two-column: Recent articles + Top authors
            html += '<div class="dashboard-grid">';

            // Recent articles
            html += '<div class="card">';
            html += '<div class="card-header"><h3>Recent Articles</h3>';
            html +=
                '<a href="#/articles" class="btn btn-sm btn-secondary">View All</a></div>';
            html += '<ul class="recent-list">';
            (stats.recent_articles || []).slice(0, 8).forEach((a) => {
                html += '<li class="recent-item">';
                html += '<div>';
                html +=
                    '<div class="recent-title">' + escapeHtml(a.title) + "</div>";
                html += '<div class="article-meta">';
                html += statusBadge(a.status);
                html +=
                    ' <span>' + formatDate(a.created_at) + "</span>";
                html += "</div></div>";
                html +=
                    '<span class="recent-date">' +
                    (a.view_count || 0) +
                    " views</span>";
                html += "</li>";
            });
            if (!stats.recent_articles || stats.recent_articles.length === 0) {
                html +=
                    '<li class="empty-state">No articles yet. <a href="#/editor">Create one</a></li>';
            }
            html += "</ul></div>";

            // Top authors
            html += '<div class="card">';
            html += '<div class="card-header"><h3>Top Authors</h3></div>';
            if (stats.top_authors && stats.top_authors.length > 0) {
                stats.top_authors.forEach((author) => {
                    html += '<div class="top-author-item">';
                    html += "<div><strong>" + escapeHtml(author.name) + "</strong>";
                    html +=
                        '<div style="font-size:0.78rem;color:var(--color-ink-muted)">' +
                        author.role +
                        "</div></div>";
                    html +=
                        '<span style="font-weight:700;color:var(--color-accent)">' +
                        author.article_count +
                        " articles</span>";
                    html += "</div>";
                });
            } else {
                html += '<div class="empty-state">No authors yet.</div>';
            }

            // Category distribution
            html += '<div style="margin-top:1.2rem;padding-top:1rem;border-top:1px solid var(--color-border-light)">';
            html += "<h4 style="font-size:0.95rem;margin-bottom:0.6rem">Categories</h4>";
            if (stats.category_distribution && stats.category_distribution.length > 0) {
                stats.category_distribution.forEach((cat) => {
                    html += '<div class="top-author-item">';
                    html += "<span>" + escapeHtml(cat.name) + "</span>";
                    html +=
                        '<span style="font-weight:600">' +
                        cat.article_count +
                        "</span>";
                    html += "</div>";
                });
            } else {
                html += '<div class="empty-state">No categories yet.</div>';
            }
            html += "</div>";
            html += "</div>"; // card

            html += "</div>"; // dashboard-grid

            // Quick actions
            html += '<div class="card" style="margin-top:1.5rem">';
            html += '<div class="card-header"><h3>Quick Actions</h3></div>';
            html += '<div class="btn-group">';
            html +=
                '<a href="#/editor" class="btn btn-primary">New Article</a>';
            html +=
                '<a href="#/categories" class="btn btn-secondary">Manage Categories</a>';
            html +=
                '<a href="#/articles" class="btn btn-secondary">Browse Articles</a>';
            html += "</div></div>";

            container().innerHTML = html;
        } catch (err) {
            container().innerHTML =
                '<div class="empty-state"><h3>Error loading dashboard</h3><p>' +
                escapeHtml(err.message) +
                "</p></div>";
        }
    }

    // ── Articles List View ──────────────────────────────────────────────
    async function renderArticles() {
        container().innerHTML = '<div class="loading">Loading articles...</div>';
        try {
            const [articlesData, categories] = await Promise.all([
                apiGet("/articles?page_size=50"),
                apiGet("/categories"),
            ]);
            const articles = articlesData.articles || [];

            let html = "";
            html += '<div class="page-header">';
            html += "<h2>Articles</h2>";
            html +=
                '<p class="subtitle">' +
                articlesData.total +
                " articles in the newsroom</p>";
            html += "</div>";

            // Filters
            html += '<div class="filters-bar">';
            html += '<select id="filter-status">';
            html += '<option value="">All Statuses</option>';
            html += '<option value="draft">Draft</option>';
            html += '<option value="in_review">In Review</option>';
            html += '<option value="published">Published</option>';
            html += '<option value="archived">Archived</option>';
            html += "</select>";
            html += '<select id="filter-category">';
            html += '<option value="">All Categories</option>';
            categories.forEach((c) => {
                html +=
                    '<option value="' + c.id + '">' + escapeHtml(c.name) + "</option>";
            });
            html += "</select>";
            html +=
                '<input type="text" id="filter-search" placeholder="Filter by title..." />';
            html +=
                '<a href="#/editor" class="btn btn-primary btn-sm">+ New Article</a>';
            html += "</div>";

            // Article list
            html += '<div class="article-list" id="article-list">';
            if (articles.length === 0) {
                html +=
                    '<div class="empty-state"><h3>No Articles Yet</h3><p>Create your first article to get started.</p></div>';
            }
            articles.forEach((a) => {
                html += buildArticleRow(a);
            });
            html += "</div>";

            container().innerHTML = html;

            // Store articles for filtering
            window._nfArticles = articles;

            // Filter handlers
            document.getElementById("filter-status").addEventListener("change", filterArticles);
            document.getElementById("filter-category").addEventListener("change", filterArticles);
            document.getElementById("filter-search").addEventListener("input", filterArticles);

        } catch (err) {
            container().innerHTML =
                '<div class="empty-state"><h3>Error</h3><p>' +
                escapeHtml(err.message) +
                "</p></div>";
        }
    }

    function buildArticleRow(a) {
        const sc = seoClass(a.seo_score);
        let row = '<div class="article-item" data-id="' + a.id + '"';
        row += ' data-status="' + a.status + '"';
        row += ' data-category="' + (a.category_id || "") + '"';
        row += ' data-title="' + escapeHtml(a.title).toLowerCase() + '">';
        row += "<div>";
        row += '<div class="article-title">' + escapeHtml(a.title) + "</div>";
        row += '<div class="article-excerpt">' + escapeHtml(a.excerpt || "").substring(0, 120) + "</div>";
        row += '<div class="article-meta">';
        row += statusBadge(a.status);
        if (a.category_name) row += " <span>" + escapeHtml(a.category_name) + "</span>";
        if (a.author_name) row += " <span>by " + escapeHtml(a.author_name) + "</span>";
        row += " <span>" + formatDate(a.created_at) + "</span>";
        row += "</div></div>";
        row += '<div class="article-actions">';
        row += '<div class="seo-score seo-' + sc + '">';
        row += '<span class="seo-dot"></span> SEO: ' + Math.round(a.seo_score) + "</div>";
        row += '<span style="font-size:0.78rem;color:var(--color-ink-muted)">' + (a.view_count || 0) + " views</span>";
        row +=
            '<button class="btn btn-sm btn-secondary" onclick="event.stopPropagation();window.location.hash='#/editor/' +
            a.id +
            "';">Edit</button>";
        row += "</div></div>";
        return row;
    }

    function filterArticles() {
        const status = document.getElementById("filter-status").value;
        const category = document.getElementById("filter-category").value;
        const search = document.getElementById("filter-search").value.toLowerCase();

        const articles = window._nfArticles || [];
        const filtered = articles.filter((a) => {
            if (status && a.status !== status) return false;
            if (category && String(a.category_id) !== category) return false;
            if (search && !a.title.toLowerCase().includes(search)) return false;
            return true;
        });

        const listEl = document.getElementById("article-list");
        if (filtered.length === 0) {
            listEl.innerHTML =
                '<div class="empty-state"><h3>No matching articles</h3></div>';
            return;
        }
        listEl.innerHTML = filtered.map(buildArticleRow).join("");
    }

    // ── Editor View ─────────────────────────────────────────────────────
    async function renderEditor(articleId) {
        container().innerHTML = '<div class="loading">Loading editor...</div>';

        let article = null;
        let categories = [];
        let authors = [];
        let tags = [];
        try {
            [categories, authors, tags] = await Promise.all([
                apiGet("/categories"),
                apiGet("/authors"),
                apiGet("/tags"),
            ]);
            if (articleId) {
                article = await apiGet("/articles/" + articleId);
            }
        } catch (err) {
            container().innerHTML =
                '<div class="empty-state"><h3>Error</h3><p>' +
                escapeHtml(err.message) + "</p></div>";
            return;
        }

        const isEdit = !!article;
        let html = "";

        html += '<div class="page-header">';
        html += "<h2>" + (isEdit ? "Edit Article" : "New Article") + "</h2>";
        html +=
            '<p class="subtitle">' +
            (isEdit ? "Editing: " + escapeHtml(article.title) : "Create a new article") +
            "</p></div>";

        html += '<div class="editor-layout">';

        // Main editor
        html += '<div class="editor-main">';

        html += '<div class="form-group">';
        html += "<label>Title</label>";
        html +=
            '<input type="text" id="ed-title" placeholder="Article title..." value="' +
            escapeHtml(article ? article.title : "") +
            '" />';
        html += "</div>";

        html += '<div class="form-group">';
        html += "<label>Excerpt</label>";
        html +=
            '<textarea id="ed-excerpt" rows="3" placeholder="Brief summary...">' +
            escapeHtml(article ? article.excerpt : "") +
            "</textarea></div>";

        html += '<div class="form-group">';
        html += "<label>Body</label>";
        html +=
            '<textarea id="ed-body" class="body-editor" placeholder="Write your article content here...">' +
            escapeHtml(article ? article.body : "") +
            "</textarea></div>";

        html += '<div class="form-group">';
        html += "<label>Meta Description</label>";
        html +=
            '<textarea id="ed-meta" rows="2" placeholder="SEO meta description...">' +
            escapeHtml(article ? article.meta_description : "") +
            "</textarea></div>";

        html += '<div class="form-group">';
        html += "<label>Featured Image URL</label>";
        html +=
            '<input type="text" id="ed-image" placeholder="https://..." value="' +
            escapeHtml(article ? article.featured_image_url : "") +
            '" /></div>';

        html += "</div>"; // editor-main

        // Sidebar
        html += '<div class="editor-sidebar">';

        // Actions card
        html += '<div class="card">';
        html += '<div class="card-header"><h3>Publish</h3></div>';
        if (isEdit) {
            html += '<p style="margin-bottom:0.8rem">Status: ' + statusBadge(article.status) + "</p>";
        }
        html += '<div class="btn-group" style="flex-direction:column">';
        html += '<button class="btn btn-primary" id="btn-save">' + (isEdit ? "Update" : "Save Draft") + "</button>";
        if (isEdit && article.status === "draft") {
            html +=
                '<button class="btn btn-warning btn-sm" id="btn-to-review">Submit for Review</button>';
        }
        if (isEdit && article.status === "in_review") {
            html +=
                '<button class="btn btn-success btn-sm" id="btn-publish">Publish</button>';
            html +=
                '<button class="btn btn-secondary btn-sm" id="btn-to-draft">Back to Draft</button>';
        }
        if (isEdit && article.status === "published") {
            html +=
                '<button class="btn btn-secondary btn-sm" id="btn-archive">Archive</button>';
        }
        if (isEdit && article.status === "archived") {
            html +=
                '<button class="btn btn-secondary btn-sm" id="btn-unarchive">Revert to Draft</button>';
        }
        if (isEdit) {
            html +=
                '<button class="btn btn-secondary btn-sm" id="btn-delete" style="color:var(--color-danger)">Delete</button>';
        }
        html += "</div></div>";

        // Category & Author
        html += '<div class="card">';
        html += '<div class="card-header"><h3>Details</h3></div>';
        html += '<div class="form-group">';
        html += "<label>Category</label>";
        html += '<select id="ed-category">';
        html += '<option value="">-- None --</option>';
        categories.forEach((c) => {
            const sel = article && article.category_id === c.id ? " selected" : "";
            html +=
                '<option value="' + c.id + '"' + sel + ">" + escapeHtml(c.name) + "</option>";
        });
        html += "</select></div>";

        html += '<div class="form-group">';
        html += "<label>Author</label>";
        html += '<select id="ed-author">';
        html += '<option value="">-- None --</option>';
        authors.forEach((a) => {
            const sel = article && article.author_id === a.id ? " selected" : "";
            html +=
                '<option value="' + a.id + '"' + sel + ">" + escapeHtml(a.name) + "</option>";
        });
        html += "</select></div>";

        html += '<div class="form-group">';
        html += "<label>Tags</label>";
        html += '<div id="ed-tags" style="display:flex;flex-wrap:wrap;gap:0.3rem">';
        tags.forEach((t) => {
            const checked =
                article && article.tag_names && article.tag_names.includes(t.name)
                    ? " checked"
                    : "";
            html +=
                '<label style="font-size:0.82rem;display:flex;align-items:center;gap:0.25rem">' +
                '<input type="checkbox" value="' + t.id + '"' + checked + " /> " +
                escapeHtml(t.name) +
                "</label>";
        });
        if (tags.length === 0) html += '<span style="font-size:0.82rem;color:var(--color-ink-muted)">No tags created yet</span>';
        html += "</div></div>";
        html += "</div>";

        // SEO Score panel
        html += '<div class="seo-panel" id="seo-panel">';
        html += "<h4>SEO Score</h4>";
        html += '<div id="seo-score-display">';
        if (isEdit && article.seo_details) {
            html += renderSeoPanel(article.seo_details);
        } else {
            html += '<p style="font-size:0.85rem;color:var(--color-ink-muted)">Start writing to see your SEO score</p>';
        }
        html += "</div></div>";

        html += "</div>"; // editor-sidebar
        html += "</div>"; // editor-layout

        container().innerHTML = html;

        // ── Event handlers ──────────────────────────────────────────────
        // Save / Create
        document.getElementById("btn-save").addEventListener("click", async () => {
            const data = gatherEditorData();
            try {
                if (isEdit) {
                    await apiPut("/articles/" + articleId, data);
                    showToast("Article updated!", "success");
                    navigateTo("#/editor/" + articleId);
                } else {
                    const created = await apiPost("/articles", data);
                    showToast("Article created!", "success");
                    navigateTo("#/editor/" + created.id);
                }
            } catch (err) {
                showToast("Error: " + err.message, "error");
            }
        });

        // Workflow buttons
        function bindTransition(btnId, targetStatus) {
            const btn = document.getElementById(btnId);
            if (btn) {
                btn.addEventListener("click", async () => {
                    try {
                        await apiFetch("/articles/" + articleId + "/transition?target_status=" + targetStatus, { method: "POST" });
                        showToast("Status changed to " + targetStatus, "success");
                        navigateTo("#/editor/" + articleId);
                    } catch (err) {
                        showToast("Error: " + err.message, "error");
                    }
                });
            }
        }
        bindTransition("btn-to-review", "in_review");
        bindTransition("btn-publish", "published");
        bindTransition("btn-to-draft", "draft");
        bindTransition("btn-archive", "archived");
        bindTransition("btn-unarchive", "draft");

        // Delete
        const delBtn = document.getElementById("btn-delete");
        if (delBtn) {
            delBtn.addEventListener("click", async () => {
                if (!confirm("Delete this article permanently?")) return;
                try {
                    await apiDelete("/articles/" + articleId);
                    showToast("Article deleted", "success");
                    navigateTo("#/articles");
                } catch (err) {
                    showToast("Error: " + err.message, "error");
                }
            });
        }

        // Live SEO preview with debounce
        let seoTimer = null;
        function scheduleSeoUpdate() {
            clearTimeout(seoTimer);
            seoTimer = setTimeout(updateSeoPreview, 600);
        }
        ["ed-title", "ed-body", "ed-meta", "ed-excerpt"].forEach((id) => {
            const el = document.getElementById(id);
            if (el) el.addEventListener("input", scheduleSeoUpdate);
        });
    }

    function gatherEditorData() {
        const tagCheckboxes = document.querySelectorAll('#ed-tags input[type="checkbox"]:checked');
        const tagIds = Array.from(tagCheckboxes).map((cb) => parseInt(cb.value, 10));
        const catVal = document.getElementById("ed-category").value;
        const authVal = document.getElementById("ed-author").value;

        return {
            title: document.getElementById("ed-title").value,
            body: document.getElementById("ed-body").value,
            excerpt: document.getElementById("ed-excerpt").value,
            meta_description: document.getElementById("ed-meta").value,
            featured_image_url: document.getElementById("ed-image").value,
            category_id: catVal ? parseInt(catVal, 10) : null,
            author_id: authVal ? parseInt(authVal, 10) : null,
            tag_ids: tagIds,
        };
    }

    async function updateSeoPreview() {
        const title = document.getElementById("ed-title").value;
        const body = document.getElementById("ed-body").value;
        const meta = document.getElementById("ed-meta").value;
        // Generate a simple slug from title for preview
        const slug = title
            .toLowerCase()
            .replace(/[^a-z0-9\s-]/g, "")
            .replace(/[\s_]+/g, "-")
            .replace(/-+/g, "-")
            .substring(0, 75);

        try {
            const params = new URLSearchParams({
                title: title,
                meta_description: meta,
                body: body,
                slug: slug,
            });
            const result = await apiFetch("/seo/preview?" + params.toString(), { method: "POST" });
            document.getElementById("seo-score-display").innerHTML = renderSeoPanel(result);
        } catch (err) {
            // Silently fail for preview
        }
    }

    function renderSeoPanel(seo) {
        const overall = seo.overall_score || 0;
        const sc = seoClass(overall);
        let html = "";
        html += '<div style="text-align:center;margin-bottom:1rem">';
        html +=
            '<div style="font-size:2rem;font-weight:900;color:var(--color-' +
            (sc === "good" ? "success" : sc === "ok" ? "warning" : "danger") +
            ')">' + Math.round(overall) + "</div>";
        html += '<div style="font-size:0.78rem;text-transform:uppercase;letter-spacing:1px">' + seoLabel(overall) + "</div>";
        html += '<div class="seo-bar"><div class="seo-bar-fill ' + sc + '" style="width:' + overall + '%"></div></div>';
        html += "</div>";

        const components = [
            ["Title", seo.title_score],
            ["Meta Desc", seo.meta_description_score],
            ["Body", seo.body_score],
            ["Slug", seo.slug_score],
            ["Keywords", seo.keyword_density_score],
        ];
        components.forEach(([label, score]) => {
            if (score === undefined) return;
            html += '<div class="seo-detail-row">';
            html += '<span class="seo-detail-label">' + label + "</span>";
            html += '<span class="seo-detail-value">' + Math.round(score) + "/100</span>";
            html += "</div>";
        });

        // Detail messages
        if (seo.details) {
            html += '<div style="margin-top:0.8rem;font-size:0.78rem">';
            Object.entries(seo.details).forEach(([key, msg]) => {
                html += '<p style="margin-bottom:0.3rem;color:var(--color-ink-light)">' + escapeHtml(msg) + "</p>";
            });
            html += "</div>";
        }
        return html;
    }

    // ── Categories View ─────────────────────────────────────────────────
    async function renderCategories() {
        container().innerHTML = '<div class="loading">Loading categories...</div>';
        try {
            const categories = await apiGet("/categories");

            let html = "";
            html += '<div class="page-header">';
            html += "<h2>Categories</h2>";
            html += '<p class="subtitle">Manage content categories</p>';
            html += "</div>";

            // Create form
            html += '<div class="card" style="margin-bottom:1.5rem">';
            html += '<div class="card-header"><h3>Add Category</h3></div>';
            html +=
                '<div style="display:flex;gap:0.8rem;align-items:flex-end;flex-wrap:wrap">';
            html += '<div class="form-group" style="flex:1;min-width:200px">';
            html += "<label>Name</label>";
            html +=
                '<input type="text" id="cat-name" placeholder="Category name" />';
            html += "</div>";
            html += '<div class="form-group" style="flex:2;min-width:200px">';
            html += "<label>Description</label>";
            html +=
                '<input type="text" id="cat-desc" placeholder="Description (optional)" />';
            html += "</div>";
            html += '<div class="form-group">';
            html += "<label>Parent</label>";
            html += '<select id="cat-parent">';
            html += '<option value="">-- None (Top Level) --</option>';
            categories.forEach((c) => {
                html +=
                    '<option value="' + c.id + '">' + escapeHtml(c.name) + "</option>";
            });
            html += "</select></div>";
            html +=
                '<button class="btn btn-primary" id="btn-add-cat">Add</button>';
            html += "</div></div>";

            // Category list
            html += '<ul class="category-tree">';
            if (categories.length === 0) {
                html +=
                    '<div class="empty-state"><h3>No categories yet</h3><p>Add your first category above.</p></div>';
            }
            categories.forEach((c) => {
                html += '<li class="category-item" data-id="' + c.id + '">';
                html += '<div class="category-info">';
                html += "<h4>" + escapeHtml(c.name) + "</h4>";
                html +=
                    "<p>" +
                    escapeHtml(c.description || "No description") +
                    (c.parent_id ? " (sub-category)" : "") +
                    "</p>";
                html += "</div>";
                html += '<div style="display:flex;align-items:center;gap:1rem">';
                html += '<span class="category-count">' + (c.article_count || 0) + "</span>";
                html +=
                    '<button class="btn btn-sm btn-secondary cat-delete-btn" data-id="' +
                    c.id +
                    '">Delete</button>';
                html += "</div></li>";
            });
            html += "</ul>";

            container().innerHTML = html;

            // Add category handler
            document.getElementById("btn-add-cat").addEventListener("click", async () => {
                const name = document.getElementById("cat-name").value.trim();
                if (!name) {
                    showToast("Category name is required", "error");
                    return;
                }
                const parentVal = document.getElementById("cat-parent").value;
                try {
                    await apiPost("/categories", {
                        name: name,
                        description: document.getElementById("cat-desc").value,
                        parent_id: parentVal ? parseInt(parentVal, 10) : null,
                    });
                    showToast("Category created!", "success");
                    renderCategories();
                } catch (err) {
                    showToast("Error: " + err.message, "error");
                }
            });

            // Delete handlers
            document.querySelectorAll(".cat-delete-btn").forEach((btn) => {
                btn.addEventListener("click", async () => {
                    const id = btn.getAttribute("data-id");
                    if (!confirm("Delete this category?")) return;
                    try {
                        await apiDelete("/categories/" + id);
                        showToast("Category deleted", "success");
                        renderCategories();
                    } catch (err) {
                        showToast("Error: " + err.message, "error");
                    }
                });
            });

        } catch (err) {
            container().innerHTML =
                '<div class="empty-state"><h3>Error</h3><p>' +
                escapeHtml(err.message) + "</p></div>";
        }
    }

    // ── Global Search ───────────────────────────────────────────────────
    const globalSearch = document.getElementById("global-search");
    if (globalSearch) {
        let searchTimer = null;
        globalSearch.addEventListener("keydown", (e) => {
            if (e.key === "Enter") {
                e.preventDefault();
                doGlobalSearch(globalSearch.value);
            }
        });
        globalSearch.addEventListener("input", () => {
            clearTimeout(searchTimer);
            searchTimer = setTimeout(() => {
                if (globalSearch.value.length >= 3) {
                    doGlobalSearch(globalSearch.value);
                }
            }, 500);
        });
    }

    async function doGlobalSearch(query) {
        if (!query.trim()) return;
        container().innerHTML = '<div class="loading">Searching...</div>';
        try {
            const results = await apiGet("/search?q=" + encodeURIComponent(query));
            let html = "";
            html += '<div class="page-header">';
            html += "<h2>Search Results</h2>";
            html +=
                '<p class="subtitle">Found ' +
                results.total +
                ' results for "' +
                escapeHtml(query) +
                '"</p></div>';

            html += '<div class="search-results">';
            if (results.results.length === 0) {
                html +=
                    '<div class="empty-state"><h3>No results found</h3><p>Try different keywords.</p></div>';
            }
            results.results.forEach((r) => {
                html += '<div class="search-result-item" style="cursor:pointer" onclick="window.location.hash='#/editor/' + r.id + ''">';
                html += "<h4>" + escapeHtml(r.title) + "</h4>";
                html +=
                    "<p>" + escapeHtml(r.excerpt || "").substring(0, 200) + "</p>";
                html += '<div class="article-meta" style="margin-top:0.4rem">';
                html += statusBadge(r.status);
                html += " <span>" + formatDate(r.created_at) + "</span>";
                html += " <span>" + (r.view_count || 0) + " views</span>";
                html += "</div></div>";
            });
            html += "</div>";

            container().innerHTML = html;
            // Update nav
            document.querySelectorAll(".nav-link").forEach((el) => el.classList.remove("active"));
        } catch (err) {
            container().innerHTML =
                '<div class="empty-state"><h3>Search Error</h3><p>' +
                escapeHtml(err.message) + "</p></div>";
        }
    }

    // ── Initialize ──────────────────────────────────────────────────────
    handleRoute();
})();
