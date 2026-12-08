-- Neovim integration for terminal-theme-switch.
--
-- Reads the generated appearance file on a timer; never parses stdout.
local M = {}

local state_root
if vim.fn.has("win32") == 1 then
	state_root = vim.env.LOCALAPPDATA or (vim.env.USERPROFILE .. "/AppData/Local")
else
	state_root = vim.env.XDG_STATE_HOME or (vim.env.HOME .. "/.local/state")
end
local appearance_file = state_root .. "/terminal-theme-switch/appearance"
local last_appearance
local schemes = {}

local function apply(appearance)
	local scheme = schemes[appearance]
	if not scheme then
		return
	end
	if vim.g.colors_name == scheme and vim.o.background == appearance then
		return
	end
	vim.o.background = appearance
	vim.cmd.colorscheme(scheme)
end

local function saved_appearance()
	local ok, lines = pcall(vim.fn.readfile, appearance_file)
	if not ok then
		return
	end
	local appearance = lines[1]
	if appearance == "dark" or appearance == "light" then
		return appearance
	end
end

local function run(command)
	local result = vim.system({ "terminal-theme-switch", command }, { text = true }):wait()
	if result.code ~= 0 then
		vim.notify(
			"terminal-theme-switch: " .. vim.trim(result.stderr),
			vim.log.levels.ERROR
		)
		return
	end
	local appearance = saved_appearance()
	if appearance then
		last_appearance = appearance
		apply(appearance)
	end
end

function M.cycle()
	run("cycle")
end

function M.setup(opts)
	schemes = { dark = opts and opts.dark, light = opts and opts.light }
	if not schemes.dark or not schemes.light then
		vim.notify(
			"terminal-theme-switch: setup({ dark = ..., light = ... }) required",
			vim.log.levels.ERROR
		)
		return
	end
	last_appearance = saved_appearance() or "dark"
	apply(last_appearance)

	local timer = vim.uv.new_timer()
	timer:start(
		1000,
		1000,
		vim.schedule_wrap(function()
			local appearance = saved_appearance()
			if appearance and appearance ~= last_appearance then
				last_appearance = appearance
				apply(appearance)
			end
		end)
	)
end

return M
