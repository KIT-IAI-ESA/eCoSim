import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  docs: [
    'intro',
    {
      type: 'category',
      label: 'Getting started',
      collapsed: false,
      items: [
        'getting-started/quick-start',
        'getting-started/installation',
        'getting-started/your-own-models',
        'getting-started/house-with-four-fmus',
        'guides/troubleshooting',
      ],
    },
    {
      type: 'category',
      label: 'Guides',
      items: [
        'guides/run-a-simulation',
        'guides/results',
        'guides/python-client',
        'guides/matlab-client',
        'guides/pyro5-client',
        'guides/hpc-cluster',
        'guides/docker',
      ],
    },
    {
      type: 'category',
      label: 'Reference',
      items: ['reference/command-line', 'reference/configuration-files', 'reference/glossary'],
    },
    {
      type: 'category',
      label: 'Development',
      items: [
        'development/project-setup',
        'development/architecture',
        'development/developing',
        'development/testing',
        'development/dependencies',
        'development/adding-a-subproject',
        'development/coding-guidelines',
        'development/tips',
        'development/releasing',
        'development/release-history',
        {
          type: 'category',
          label: 'Technical notes',
          items: [
            'development/tech/hpc-cheat-sheet',
            'development/tech/multi-threading-fmpy',
            'development/performance/performance-machines',
          ],
        },
      ],
    },
  ],
};

export default sidebars;
