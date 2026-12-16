rex.set("resume.trust.codex.detect", true)
-- Rex 1.0.1 matches the versioned executable reported by Homebrew Codex.
local brew_codex = rex.exec({ "/bin/realpath", "/opt/homebrew/bin/codex" }, { timeout = 2 })
if brew_codex and brew_codex.ok then
  local path = brew_codex.stdout:match("^(/opt/homebrew/Caskroom/codex/[%w.%-]+/bin/codex)%s*$")
  if path then
    rex.set("resume.trust.codex.command", { { "codex", path }, "resume", rex.match.uuid })
  end
end

rex.bind("ctrl+a>r", "client.config.reload")
rex.bind("ctrl+a>ctrl+a", "pane.send_key", { key = "ctrl+a" })

rex.bind("ctrl+a>h", "pane.focus", { direction = "left" })
rex.bind("ctrl+a>j", "pane.focus", { direction = "down" })
rex.bind("ctrl+a>k", "pane.focus", { direction = "up" })
rex.bind("ctrl+a>l", "pane.focus", { direction = "right" })
rex.bind("ctrl+a>z", "pane.zoom")

rex.mode("repeat", { exclusive = true })
rex.bind("ctrl+a>ctrl+r", "client.mode.enter", { name = "repeat" })
rex.bind("repeat/enter", "client.mode.exit")
rex.bind("repeat/escape", "client.mode.exit")

rex.bind("ctrl+a>shift+,", "pane.resize", { amount = 5, direction = "left" })
rex.bind("repeat/shift+,", "pane.resize", { amount = 5, direction = "left" })
rex.bind("ctrl+a>shift+.", "pane.resize", { amount = 5, direction = "right" })
rex.bind("repeat/shift+.", "pane.resize", { amount = 5, direction = "right" })
rex.bind("ctrl+a>shift+=", "pane.resize", { amount = 5, direction = "up" })
rex.bind("repeat/shift+=", "pane.resize", { amount = 5, direction = "up" })
rex.bind("ctrl+a>shift+h", "pane.resize", { amount = 5, direction = "left" })
rex.bind("repeat/shift+h", "pane.resize", { amount = 5, direction = "left" })
rex.bind("ctrl+a>shift+j", "pane.resize", { amount = 5, direction = "down" })
rex.bind("repeat/shift+j", "pane.resize", { amount = 5, direction = "down" })
rex.bind("ctrl+a>shift+k", "pane.resize", { amount = 5, direction = "up" })
rex.bind("repeat/shift+k", "pane.resize", { amount = 5, direction = "up" })
rex.bind("ctrl+a>shift+l", "pane.resize", { amount = 5, direction = "right" })
rex.bind("repeat/shift+l", "pane.resize", { amount = 5, direction = "right" })

rex.bind("ctrl+a>shift+\\", "pane.split", { direction = "right" })
rex.bind("ctrl+a>-", "pane.split", { direction = "down" })
rex.bind("alt+left", "client.tab.previous")
rex.bind("alt+right", "client.tab.next")
rex.bind("ctrl+a>ctrl+h", "client.tab.previous")
rex.bind("ctrl+a>ctrl+l", "client.tab.next")
require("rex-window-picker").setup{
  picker = "fzf",
  preview = true,
  vim_mode = true,
}
require("rexdiff")
rex.bind("ctrl+a>d", "rexdiff_toggle")
rex.bind("ctrl+a>[", "pane.copy_mode.enter")

rex.action{
  name = "search_rex_shortcuts",
  title = "Search Rex shortcuts",
  category = "Rex",
  run = function()
    return assert(rex.session.new_layer{
      bounds = { 0.13, 0.12, 0.74, 0.76 },
      focus = true,
      layout = rex.layout.block{
        flavor = "com.superlogical.terminal.shell",
        label = "Rex shortcuts",
        options = {
          command = { "/bin/sh", "-c", [[
            rex keymap --json | jq -r '
              .bindings | sort_by(.mode, .keys)[] |
              ((if .mode then .mode + "/" else "" end) + (.keys | join(" "))) + "\t" +
              (.action | gsub("[._]"; " ")) +
              (if .args then " · " + (.args | map(tostring) | join(", ")) else "" end)
            ' | fzf --layout=reverse --tabstop=20 --prompt='Rex shortcuts > ' \
                --header='Search config bindings  ·  Enter / Esc to close' >/dev/null
          ]] },
        },
      },
    })
  end,
}
rex.bind("ctrl+a>shift+/", "search_rex_shortcuts")

require("rexweb").setup{}

local function worktree_agent(path, worktree)
  -- Linked worktrees can live outside the main checkout's directory.
  local root = os.getenv("HOME") .. "/Develop/bebit/"
  if (worktree.main or path):sub(1, #root) == root then return "claude" end

  local origin = rex.exec({ "git", "-C", path, "remote", "get-url", "origin" }, { timeout = 3 })
  if origin and origin.ok and origin.stdout:lower():find("[:/]bebit%-tech/") then return "claude" end
  return "codex"
end

require("rex-worktrunk").setup{
  group = "tab",
  base = false,
  script = "~/.config/rex/worktree-picker.sh",
  layout = function(_, path, worktree)
    local shell = "com.superlogical.terminal.shell"
    return rex.layout.horizontal(0.65,
      rex.layout.block{ flavor = shell, options = { cwd = path, command = { worktree_agent(path, worktree) } } },
      rex.layout.block{ flavor = shell, options = { cwd = path } })
  end,
}

rex.bind("ctrl+a>g", "worktree")
rex.bind("ctrl+a>shift+g", "worktree_remove")

require("rex-info")
rex.bind("ctrl+a>i", "rex_info_toggle")

local function focused_cwd(ctx)
  local proc = assert(rex.block.call("com.superlogical.terminal", "process", { block_id = ctx.block_id }))
  local cwd = (proc.foreground or {}).cwd or (proc.child or {}).cwd
  if not cwd or cwd == "" then error("Cannot determine the focused pane's directory", 0) end
  return cwd
end

rex.action{
  name = "worktree_scratch",
  title = "Create scratch worktree",
  category = "Worktree",
  run = function(ctx)
    return assert(rex.session.new_layer{
      bounds = { 0.15, 0.1, 0.7, 0.8 },
      focus = true,
      layout = rex.layout.block{
        flavor = "com.superlogical.terminal.shell",
        label = "New worktree",
        options = {
          cwd = focused_cwd(ctx),
          command = { "/bin/sh", "-c", [[
            id=$(uuidgen) || exit 1
            exec "$HOME/.config/rex/worktree-picker.sh" switch "scratch-${id%%-*}"
          ]] },
        },
      },
    })
  end,
}
rex.bind("ctrl+a>n", "worktree_scratch")

rex.action{
  name = "github_pr_review",
  title = "Review current worktree PR",
  category = "GitHub",
  args = { placement = "string?" },
  run = function(ctx, args)
    local cwd = focused_cwd(ctx)
    local result = assert(rex.exec({ "/bin/zsh", "-lc", "gh pr view --json number --jq .number" },
      { cwd = cwd, timeout = 15 }))
    if not result.ok then error(result.stderr, 0) end
    local number = assert(result.stdout:match("^%s*(%d+)%s*$"), "Expected a PR number from gh")
    local review = rex.layout.block{
      flavor = "com.superlogical.terminal.shell",
      label = "PR #" .. number,
      options = { cwd = cwd, command = { "gh", "pr-review", number } },
    }
    if args.placement == "overlay" then
      return assert(rex.session.new_layer{
        bounds = { 0.04, 0.04, 0.92, 0.92 },
        focus = true,
        layout = review,
      })
    end
    return assert(rex.session.new_split{
      anchor_id = ctx.block_id,
      direction = "horizontal",
      side = "after",
      ratio = 0.5,
      focus = true,
      layout = review,
    })
  end,
}
rex.bind("ctrl+a>p", "github_pr_review")
rex.bind("ctrl+a>shift+p", "github_pr_review", { placement = "overlay" })
