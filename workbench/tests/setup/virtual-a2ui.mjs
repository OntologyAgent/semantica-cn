// `--import` entry: register the hooks that serve `virtual:a2ui-catalog` in Node.
import { register } from 'node:module';

register('./virtual-a2ui-hooks.mjs', import.meta.url);
