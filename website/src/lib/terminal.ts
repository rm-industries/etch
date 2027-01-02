import type { ShikiConfig } from 'astro';

export const terminalClasses =
  'terminal mockup-code w-full min-w-0 bg-base-300 text-base-content shadow-xl [&_pre]:pl-6 [&_pre]:before:hidden';

export const terminalCodeBlocks = {
  name: 'etch:terminal-code-blocks',
  root(this: void, node) {
    node.children = node.children.map((child) => {
      if (child.type !== 'element' || child.tagName !== 'pre') return child;
      if (child.properties) delete child.properties.tabindex;
      return {
        type: 'element',
        tagName: 'div',
        properties: {
          className: [...terminalClasses.split(' '), 'not-prose', 'my-6'],
          tabindex: '0',
        },
        children: [child],
      };
    });
  },
} satisfies NonNullable<ShikiConfig['transformers']>[number];
