ADMIN_PAGE = """<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Review projects · Patchwork</title>
    <style>
        :root {
            color-scheme: light;
            --bg: #f7f4ee;
            --surface: #fff;
            --ink: #231f20;
            --muted: #6f6862;
            --line: #e5ded3;
            --red: #ec3750;
            --green: #168b65;
            --amber: #a15c00;
            --radius: 16px;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
        }
        * { box-sizing: border-box; }
        body { margin: 0; background: var(--bg); color: var(--ink); }
        button, input, textarea { font: inherit; }
        button { cursor: pointer; }
        a { color: inherit; text-decoration: none; }
        .topbar {
            position: sticky; top: 0; z-index: 4; display: flex; align-items: center;
            justify-content: space-between; gap: 18px; min-height: 68px; padding: 12px max(24px, calc((100vw - 1180px)/2));
            background: rgba(255,255,255,.92); border-bottom: 1px solid var(--line); backdrop-filter: blur(12px);
        }
        .brand, .top-actions, .identity, .button-content { display: flex; align-items: center; gap: 10px; }
        .brand { font-weight: 850; letter-spacing: -.03em; }
        .brand-mark { display: grid; width: 34px; height: 34px; place-items: center; border-radius: 11px; background: #ffe16b; }
        .brand-mark svg { width: 19px; height: 19px; }
        .top-actions { gap: 16px; color: var(--muted); font-size: .9rem; }
        .identity { max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .page { width: min(1180px, 100% - 40px); margin: 38px auto 72px; }
        .page-head { display: flex; justify-content: space-between; align-items: end; gap: 20px; margin-bottom: 24px; }
        .eyebrow { color: var(--red); font-size: .78rem; font-weight: 850; letter-spacing: .1em; text-transform: uppercase; }
        h1 { margin: 7px 0 5px; font-size: clamp(1.8rem, 4vw, 2.5rem); letter-spacing: -.045em; }
        .subhead { color: var(--muted); margin: 0; }
        .stats { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 14px; margin: 24px 0; }
        .stat, .panel { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: 0 5px 22px rgba(35,31,32,.035); }
        .stat { padding: 18px 20px; }
        .stat-label { display: flex; align-items: center; gap: 8px; color: var(--muted); font-size: .85rem; font-weight: 700; }
        .stat-label svg { width: 18px; height: 18px; }
        .stat-value { margin-top: 8px; font-size: 1.8rem; font-weight: 850; letter-spacing: -.04em; }
        .panel { overflow: hidden; }
        .toolbar { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px; padding: 18px 20px; border-bottom: 1px solid var(--line); }
        .tabs { display: flex; gap: 6px; flex-wrap: wrap; }
        .tab { padding: 8px 12px; border: 1px solid transparent; border-radius: 9px; background: transparent; color: var(--muted); font-size: .86rem; font-weight: 750; }
        .tab[aria-pressed="true"] { background: #fff0f1; border-color: #ffd0d6; color: #a91d32; }
        .search { min-width: min(280px, 100%); padding: 10px 12px; border: 1px solid var(--line); border-radius: 10px; outline: none; }
        .search:focus, .field:focus { border-color: var(--red); box-shadow: 0 0 0 3px rgba(236,55,80,.12); }
        .queue { display: grid; gap: 0; }
        .project { display: grid; grid-template-columns: 116px minmax(0,1fr) auto; gap: 18px; align-items: center; padding: 18px 20px; border-bottom: 1px solid var(--line); }
        .project:last-child { border-bottom: 0; }
        .thumb { width: 116px; height: 86px; overflow: hidden; display: grid; place-items: center; border-radius: 11px; background: #f2eee6; color: #91877c; }
        .thumb img { width: 100%; height: 100%; object-fit: cover; }
        .project-main { min-width: 0; }
        .project-title-row { display: flex; align-items: center; flex-wrap: wrap; gap: 9px; }
        .project-title { margin: 0; overflow-wrap: anywhere; font-size: 1.05rem; }
        .badge { display: inline-flex; padding: 4px 8px; border-radius: 999px; background: #fff3d6; color: var(--amber); font-size: .72rem; font-weight: 850; text-transform: capitalize; }
        .badge.approved { background: #e4f6ee; color: #13714f; }
        .badge.rejected { background: #ffebed; color: #a91d32; }
        .project-meta { margin: 6px 0 0; color: var(--muted); font-size: .84rem; overflow-wrap: anywhere; }
        .project-description { max-width: 680px; margin: 8px 0 0; color: #49433f; font-size: .9rem; white-space: pre-wrap; overflow-wrap: anywhere; }
        .project-feedback { max-width: 680px; margin: 9px 0 0; padding: 9px 11px; border-left: 3px solid var(--red); border-radius: 0 8px 8px 0; background: #fff5f5; color: #49433f; font-size: .84rem; white-space: pre-wrap; overflow-wrap: anywhere; }
        .project-links { display: flex; gap: 12px; margin-top: 8px; color: #a91d32; font-size: .84rem; font-weight: 750; }
        .actions { display: flex; justify-content: end; gap: 8px; flex-wrap: wrap; }
        .btn { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 38px; padding: 8px 12px; border: 1px solid var(--line); border-radius: 10px; background: #fff; color: var(--ink); font-size: .84rem; font-weight: 800; }
        .btn:hover { border-color: #c7bdb0; transform: translateY(-1px); }
        .btn svg { width: 16px; height: 16px; }
        .btn-primary { border-color: var(--red); background: var(--red); color: #fff; }
        .btn-approve { border-color: #bfe8d5; background: #e8f8f0; color: #126d4b; }
        .btn-reject { border-color: #ffd1d6; background: #fff1f2; color: #a91d32; }
        .empty, .notice { padding: 28px 20px; color: var(--muted); text-align: center; }
        .notice { margin: 14px 0; border: 1px solid #ffd1d6; border-radius: 12px; background: #fff1f2; color: #8f1b2b; text-align: left; }
        .reviewers { margin-top: 22px; padding: 20px; }
        .reviewers h2 { margin: 0 0 4px; font-size: 1.15rem; }
        .reviewer-form { display: flex; gap: 9px; margin-top: 14px; }
        .field { width: 100%; padding: 10px 12px; border: 1px solid var(--line); border-radius: 10px; outline: none; }
        .reviewer-list { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
        .reviewer { display: inline-flex; align-items: center; gap: 9px; padding: 7px 9px 7px 12px; border: 1px solid var(--line); border-radius: 999px; background: #faf8f5; font-size: .85rem; }
        .reviewer button { display: grid; width: 24px; height: 24px; place-items: center; border: 0; border-radius: 50%; background: #ffe5e8; color: #a91d32; }
        .modal-backdrop { position: fixed; inset: 0; z-index: 10; display: none; align-items: center; justify-content: center; padding: 20px; background: rgba(24,21,20,.55); }
        .modal-backdrop.open { display: flex; }
        .modal { width: min(620px, 100%); max-height: min(90vh, 850px); overflow: auto; padding: 22px; border: 1px solid var(--line); border-radius: 18px; background: white; box-shadow: 0 24px 70px rgba(0,0,0,.2); }
        .modal-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
        .modal-head h2 { margin: 0; font-size: 1.25rem; }
        .close { border: 0; background: none; color: var(--muted); font-size: 1.5rem; }
        .edit-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 13px; }
        .edit-grid label { display: grid; gap: 6px; font-size: .82rem; font-weight: 800; }
        .edit-grid .wide { grid-column: 1 / -1; }
        textarea.field { min-height: 120px; resize: vertical; }
        .modal-hint { margin: 6px 0 0; color: var(--muted); font-size: .78rem; }
        .modal-actions { display: flex; justify-content: end; gap: 9px; flex-wrap: wrap; margin-top: 16px; }
        .review-note-field { min-height: 96px !important; }
        [hidden] { display: none !important; }
        @media (max-width: 760px) {
            .page { width: min(100% - 28px, 1180px); margin-top: 24px; }
            .topbar { padding-inline: 14px; }
            .top-actions { gap: 9px; }
            .identity { max-width: 135px; }
            .project { grid-template-columns: 76px minmax(0,1fr); gap: 12px; padding: 15px; }
            .thumb { width: 76px; height: 76px; }
            .actions { grid-column: 1 / -1; justify-content: start; }
        }
        @media (max-width: 520px) {
            .stats { grid-template-columns: 1fr 1fr; }
            .stats .stat:last-child { grid-column: 1 / -1; }
            .page-head { align-items: start; flex-direction: column; }
            .identity { display: none; }
            .edit-grid { grid-template-columns: 1fr; }
            .edit-grid .wide { grid-column: auto; }
            .reviewer-form { align-items: stretch; flex-direction: column; }
        }
    </style>
</head>
<body>
    <header class="topbar">
        <a class="brand" href="/">
            <span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M4 12h16M4 17h16"/><path d="m8 4-4 3 4 3m8 4 4 3-4 3"/></svg></span>
            <span>Patchwork <span style="color:#ec3750">Review</span></span>
        </a>
        <div class="top-actions">
            <span id="identity" class="identity"></span>
            <a class="btn" href="/">Back to site</a>
            <button id="signOut" class="btn" type="button" aria-label="Sign out">Sign out</button>
        </div>
    </header>
    <main class="page">
        <div class="page-head">
            <div>
                <div class="eyebrow">Reviewer workspace</div>
                <h1>Project queue</h1>
                <p class="subhead">Review submissions and keep the public quilt up to date.</p>
            </div>
            <button id="refresh" class="btn" type="button">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.6 9a7 7 0 0 1 11.8-2L20 12M4 12l2.6 5a7 7 0 0 0 11.8-2"/></svg>
                Refresh
            </button>
        </div>
        <p id="notice" class="notice" role="status" hidden></p>
        <section class="stats" aria-label="Project totals">
            <article class="stat"><div class="stat-label"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>Pending</div><div id="pendingCount" class="stat-value">—</div></article>
            <article class="stat"><div class="stat-label"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>Approved</div><div id="approvedCount" class="stat-value">—</div></article>
            <article class="stat"><div class="stat-label"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 9h8M8 13h5"/></svg>Total submissions</div><div id="totalCount" class="stat-value">—</div></article>
        </section>
        <section class="panel" aria-label="Submissions">
            <div class="toolbar">
                <div class="tabs" role="group" aria-label="Filter submissions">
                    <button class="tab" type="button" data-status="pending" aria-pressed="true">Pending</button>
                    <button class="tab" type="button" data-status="approved" aria-pressed="false">Approved</button>
                    <button class="tab" type="button" data-status="rejected" aria-pressed="false">Rejected</button>
                    <button class="tab" type="button" data-status="all" aria-pressed="false">All</button>
                </div>
                <input id="search" class="search" type="search" placeholder="Search projects, cities, or owners" aria-label="Search projects">
            </div>
            <div id="queue" class="queue" aria-live="polite"></div>
        </section>
        <section id="reviewersPanel" class="panel reviewers" hidden>
            <h2>Authorized reviewers</h2>
            <p class="subhead">Only the owner can grant or revoke reviewer access.</p>
            <form id="reviewerForm" class="reviewer-form">
                <input id="reviewerEmail" class="field" type="email" autocomplete="email" placeholder="reviewer@example.com" required>
                <button class="btn btn-primary" type="submit">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>
                    Add reviewer
                </button>
            </form>
            <div id="reviewers" class="reviewer-list"></div>
        </section>
    </main>
    <div id="editModal" class="modal-backdrop" role="presentation">
        <section class="modal" role="dialog" aria-modal="true" aria-labelledby="editTitle">
            <div class="modal-head"><h2 id="editTitle">Edit project</h2><button id="closeEdit" class="close" type="button" aria-label="Close edit dialog">&times;</button></div>
            <form id="editForm">
                <div class="edit-grid">
                    <label>Project name<input id="editName" class="field" maxlength="100" required></label>
                    <label>City / location<input id="editCity" class="field" maxlength="80" required></label>
                    <label class="wide">Patch requirement<input id="editRequirement" class="field" maxlength="200" required></label>
                    <label>Coding time<input id="editHours" class="field" maxlength="40"></label>
                    <label>Demo URL<input id="editDemo" class="field" type="url" maxlength="500"></label>
                    <label class="wide">Source code URL<input id="editRepo" class="field" type="url" maxlength="500" required></label>
                    <label class="wide">Description<textarea id="editDescription" class="field" maxlength="2000" required></textarea></label>
                    <label class="wide">Reviewer note<textarea id="editReviewNote" class="field review-note-field" maxlength="2000" placeholder="I dunno, say whatever nice stuff u want to say"></textarea></label>
                </div>
                <p class="modal-hint">Optional. This note is visible to the submitter, but not on the public quilt.</p>
                <p id="editError" class="notice" role="status" hidden></p>
                <div class="modal-actions">
                    <button id="cancelEdit" class="btn" type="button">Cancel</button>
                    <button class="btn" type="submit">Save changes</button>
                    <button id="rejectProject" class="btn btn-reject" type="button">Reject</button>
                    <button id="approveProject" class="btn btn-approve" type="button">Approve</button>
                </div>
            </form>
        </section>
    </div>
    <script>
        const iconPaths = {
            edit: '<path d="m15 5 4 4M4 20l4-.8L19.2 8a2.1 2.1 0 0 0-3-3L5 16.2 4 20Z"/>',
            check: '<path d="m5 12 4 4L19 6"/>',
            close: '<path d="m6 6 12 12M18 6 6 18"/>',
            image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9" r="1.5"/><path d="m21 15-5-5L5 20"/>'
        };
        const svgIcon = (name) => {
            const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
            svg.setAttribute("viewBox", "0 0 24 24");
            svg.setAttribute("fill", "none");
            svg.setAttribute("stroke", "currentColor");
            svg.setAttribute("stroke-width", "2");
            svg.setAttribute("stroke-linecap", "round");
            svg.setAttribute("stroke-linejoin", "round");
            svg.setAttribute("aria-hidden", "true");
            svg.innerHTML = iconPaths[name];
            return svg;
        };
        const element = (tag, className, text) => {
            const node = document.createElement(tag);
            if (className) node.className = className;
            if (text !== undefined) node.textContent = text;
            return node;
        };
        let projects = [];
        let reviewers = [];
        let isOwner = false;
        let activeStatus = "pending";
        let editingProject = null;
        const $ = (selector) => document.querySelector(selector);
        const notice = $("#notice");

        async function request(url, options = {}) {
            const response = await fetch(url, {
                cache: "no-store",
                credentials: "same-origin",
                ...options,
                headers: { "Content-Type": "application/json", ...(options.headers || {}) }
            });
            const result = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(result.error || `Request failed (${response.status}).`);
            return result;
        }

        function showNotice(message) {
            notice.textContent = message;
            notice.hidden = false;
        }

        function externalUrl(value) {
            try {
                const url = new URL(value);
                return ["http:", "https:"].includes(url.protocol) ? url.href : "";
            } catch (error) {
                return "";
            }
        }

        function updateStats() {
            $("#pendingCount").textContent = projects.filter(p => p.status === "pending").length;
            $("#approvedCount").textContent = projects.filter(p => p.status === "approved").length;
            $("#totalCount").textContent = projects.length;
        }

        function projectCard(project) {
            const card = element("article", "project");
            const thumb = element("div", "thumb");
            if (project.screenshot) {
                const image = element("img");
                image.src = project.screenshot;
                image.alt = `Screenshot of ${project.title}`;
                thumb.appendChild(image);
            } else {
                thumb.appendChild(svgIcon("image"));
            }
            const main = element("div", "project-main");
            const titleRow = element("div", "project-title-row");
            titleRow.append(
                element("h2", "project-title", project.title),
                element("span", `badge ${project.status}`, project.status)
            );
            const owner = project.ownerEmail ? ` · ${project.ownerEmail}` : "";
            main.append(
                titleRow,
                element("p", "project-meta", `${project.city} · ${project.hours || "Not logged"}${owner}`),
                element("p", "project-meta", `Patch requirement: ${project.requirement}`),
                element("p", "project-description", project.description)
            );
            if (project.reviewNote) {
                const feedback = element("p", "project-feedback");
                feedback.append(
                    element("strong", "", "Reviewer note: "),
                    document.createTextNode(project.reviewNote)
                );
                main.appendChild(feedback);
            }
            const links = element("div", "project-links");
            for (const [label, value] of [
                ["Open demo", project.demoUrl],
                ["Source code", project.repoUrl],
                ["Hackatime", project.hackatimeUrl]
                ]) {
                
                const href = externalUrl(value);
                if (!href) continue;
                const link = element("a", "", label);
                link.href = href;
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                links.appendChild(link);
            }
            main.appendChild(links);

            const actions = element("div", "actions");
            const edit = element("button", "btn", "Review & edit");
            edit.type = "button";
            edit.prepend(svgIcon("edit"));
            edit.addEventListener("click", () => openEdit(project));
            actions.appendChild(edit);
            card.append(thumb, main, actions);
            return card;
        }

        function renderQueue() {
            const query = $("#search").value.trim().toLocaleLowerCase();
            const filtered = projects.filter(project => {
                const statusMatches = activeStatus === "all" || project.status === activeStatus;
                const text = [project.title, project.city, project.ownerEmail, project.requirement]
                    .join(" ").toLocaleLowerCase();
                return statusMatches && text.includes(query);
            });
            const queue = $("#queue");
            queue.replaceChildren();
            if (!filtered.length) {
                queue.appendChild(element("p", "empty", query ? "No projects match that search." : "No projects in this queue."));
                return;
            }
            filtered.forEach(project => queue.appendChild(projectCard(project)));
        }

        async function loadQueue() {
            try {
                const result = await request("/api/projects?action=queue&status=all");
                projects = result.projects;
                updateStats();
                renderQueue();
                notice.hidden = true;
            } catch (error) {
                showNotice(error.message);
            }
        }

        async function loadReviewers() {
            try {
                const result = await request("/api/projects?action=reviewers");
                reviewers = result.reviewers;
                renderReviewers();
            } catch (error) {
                showNotice(error.message);
            }
        }

        function renderReviewers() {
            const list = $("#reviewers");
            list.replaceChildren();
            reviewers.forEach(email => {
                const chip = element("span", "reviewer", email);
                const remove = element("button", "", "×");
                remove.type = "button";
                remove.setAttribute("aria-label", `Remove reviewer ${email}`);
                remove.addEventListener("click", () => removeReviewer(email));
                chip.appendChild(remove);
                list.appendChild(chip);
            });
        }

        async function addReviewer(event) {
            event.preventDefault();
            const input = $("#reviewerEmail");
            try {
                const result = await request("/api/projects?action=reviewers", {
                    method: "POST",
                    body: JSON.stringify({ email: input.value.trim() })
                });
                reviewers = result.reviewers;
                input.value = "";
                renderReviewers();
            } catch (error) {
                showNotice(error.message);
            }
        }

        async function removeReviewer(email) {
            try {
                const result = await request(`/api/projects?action=reviewers&email=${encodeURIComponent(email)}`, {
                    method: "DELETE"
                });
                reviewers = result.reviewers;
                renderReviewers();
            } catch (error) {
                showNotice(error.message);
            }
        }

        function openEdit(project) {
            editingProject = project;
            $("#editName").value = project.title;
            $("#editCity").value = project.city;
            $("#editRequirement").value = project.requirement;
            $("#editHours").value = project.hours || "";
            $("#editDemo").value = project.demoUrl || "";
            $("#editRepo").value = project.repoUrl || "";
            $("#editDescription").value = project.description;
            $("#editReviewNote").value = project.reviewNote || "";
            $("#editError").hidden = true;
            $("#editModal").classList.add("open");
            $("#editName").focus();
        }

        function closeEdit() {
            $("#editModal").classList.remove("open");
            editingProject = null;
        }

        function projectUpdate(status) {
            const data = {
                title: $("#editName").value.trim(),
                city: $("#editCity").value.trim(),
                requirement: $("#editRequirement").value.trim(),
                hours: $("#editHours").value.trim(),
                demoUrl: $("#editDemo").value.trim(),
                repoUrl: $("#editRepo").value.trim(),
                description: $("#editDescription").value.trim(),
                reviewNote: $("#editReviewNote").value.trim(),
                status
            };
            return data;
        }

        async function saveProject(status) {
            if (!editingProject) return;
            try {
                await request(`/api/projects?id=${encodeURIComponent(editingProject.id)}`, {
                    method: "PATCH",
                    body: JSON.stringify(projectUpdate(status))
                });
                closeEdit();
                await loadQueue();
            } catch (error) {
                $("#editError").textContent = error.message;
                $("#editError").hidden = false;
            }
        }

        async function saveEdit(event) {
            event.preventDefault();
            if (editingProject) await saveProject(editingProject.status);
        }

        async function initialize() {
            try {
                const permissions = await request("/api/projects?action=permissions");
                if (!permissions.isReviewer) {
                    window.location.replace("/");
                    return;
                }
                $("#identity").textContent = permissions.account.email;
                isOwner = permissions.isOwner;
                $("#reviewersPanel").hidden = !isOwner;
                await loadQueue();
                if (isOwner) await loadReviewers();
            } catch (error) {
                showNotice(error.message);
                if (error.message.includes("Sign in")) window.location.replace("/");
            }
        }

        document.querySelectorAll(".tab").forEach(tab => {
            tab.addEventListener("click", () => {
                activeStatus = tab.dataset.status;
                document.querySelectorAll(".tab").forEach(item => {
                    item.setAttribute("aria-pressed", item === tab ? "true" : "false");
                });
                renderQueue();
            });
        });
        $("#search").addEventListener("input", renderQueue);
        $("#refresh").addEventListener("click", loadQueue);
        $("#reviewerForm").addEventListener("submit", addReviewer);
        $("#editForm").addEventListener("submit", saveEdit);
        $("#approveProject").addEventListener("click", () => saveProject("approved"));
        $("#rejectProject").addEventListener("click", () => saveProject("rejected"));
        $("#closeEdit").addEventListener("click", closeEdit);
        $("#cancelEdit").addEventListener("click", closeEdit);
        $("#editModal").addEventListener("click", event => {
            if (event.target === $("#editModal")) closeEdit();
        });
        $("#signOut").addEventListener("click", async () => {
            try {
                await request("/api/auth?action=logout", { method: "POST", body: "{}" });
                window.location.assign("/");
            } catch (error) {
                showNotice(error.message);
            }
        });
        initialize();
    </script>
</body>
</html>
"""
