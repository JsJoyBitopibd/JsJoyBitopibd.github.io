export interface Role {
  title: string;
  period: string;
  /** ISO dates for <time> and JSON-LD; end undefined = present */
  start: string;
  end?: string;
  focus?: string;
  bullets: string[];
  /** How many bullets to show in the compact timeline on the home page. */
  short?: number;
}

export interface Job {
  company: string;
  location: string;
  about?: string;
  roles: Role[];
}

export const EXPERIENCE: Job[] = [
  {
    company: 'Bitopi Group',
    location: 'Dhaka, Bangladesh',
    about: 'Ready-made garment group with 10,000+ employees (Tarasima Apparels, Remi Holdings, Baridhi Garments).',
    roles: [
      {
        title: 'Junior Executive, ERP Project Coordinator',
        focus: 'DevOps, cloud infrastructure and system automation',
        period: 'Sep 2026 – Present',
        start: '2026-09',
        short: 4,
        bullets: [
          'Built a highly available 3-tier platform on AWS: an Application Load Balancer and Auto Scaling Group across two Availability Zones with health-check self-healing and an isolated MySQL tier.',
          'Delivered GitHub Actions CI/CD with a pull-based systemd deployer: every git push reaches the whole fleet in under 2 minutes, with no AWS credentials on servers; Blue/Green releases roll back in about 1 second.',
          'Designed an ECS zero-task architecture with SQS-triggered auto scaling through Lambda and step scaling, and automated EC2 provisioning with Jenkins, Terraform and Ansible pipelines.',
          'Wrote parameterized Terraform modules and Jenkins pipelines for ECS deployments and AMI operations (cross-region copy, deletion), plus Terraform that audits the platform and imports and safely destroys hand-built resources.',
          'Packaged the Bitopi Knowledge Assistant (RAG chatbot) as a 4-service Docker Compose stack on the company server; shipped 14 releases in two weeks behind 475 automated tests and an evaluation gate.',
          'Migrated monitoring to Zabbix with advanced triggers for missed jobs, EC2 health and S3 syncs, and built monitoring into critical scripts.',
          'Secured production data access: read-only SQL Server login with scripted grants and rollback, secrets kept out of source control, Active Directory (LDAPS) sign-in with per-user data scope, 0 leaks on a 34-case access test.',
          'Containerized Node.js/Express services with Docker and Docker Compose behind an Nginx reverse proxy and published versioned images to Docker Hub.',
        ],
      },
      {
        title: 'Management Trainee, ERP Project Coordinator',
        focus: 'Software engineering and infrastructure',
        period: 'Sep 2025 – Aug 2026',
        start: '2025-09',
        end: '2026-08',
        short: 3,
        bullets: [
          'Led full-cycle development of BIS (Bitopi Information System), a custom ERP on Next.js/React, .NET Core Web API and SQL Server, from requirements to live on-premise deployment, as team lead.',
          'Built and deployed VistaQ, a Daily DHU monitoring system for 120 production lines in 3 factories: Next.js admin portal, Flutter tablet app, Kotlin Android TV dashboards, .NET Core Web API and SQL Server.',
          'Designed a secure AWS network: custom VPC with public and private subnets, NAT Gateway and an Nginx reverse proxy so application servers have no public IP; deployed through EC2 user data with no SSH, HTTPS via Let’s Encrypt.',
          'Provisioned AWS resources (EC2, S3, tags) with Terraform through the full init, plan, apply and destroy lifecycle.',
          'Automated test-gated deployments of a Node.js service to EC2 with GitHub Actions self-hosted runners and PM2.',
          'Developed the Bimob and PPC Flutter apps for factory and warehouse workflows across 3 warehouses; designed SQL Server schemas and reporting queries and automated data processing with Python.',
          'Coordinated the ERP rollout at Tarasima Apparels Ltd: stakeholder engagement, site visits and progress tracking.',
        ],
      },
    ],
  },
  {
    company: 'Goinnovior Limited',
    location: 'Mirpur DOHS, Dhaka',
    roles: [
      {
        title: 'Software Engineer (promoted from Flutter Developer)',
        period: 'Aug 2024 – Sep 2025',
        start: '2024-08',
        end: '2025-09',
        short: 2,
        bullets: [
          'Built and released cross-platform Flutter apps (Android and iOS) with REST API and Firebase integration through Git/GitHub workflows, covered by unit and widget tests.',
          'Developed SecureVault, a password manager with biometric authentication, encrypted local storage and a Material 3 UI.',
          'Deployed and monitored Kaspersky Next EDR; configured enterprise firewalls, VLANs, access points and routers.',
        ],
      },
    ],
  },
  {
    company: '1000FiX Services Ltd.',
    location: 'Shewrapara, Dhaka',
    roles: [
      {
        title: 'Flutter Developer',
        period: 'Apr 2024 – Aug 2024',
        start: '2024-04',
        end: '2024-08',
        short: 1,
        bullets: [
          'Built FixMate, a service-booking app with real-time ticket tracking, and an offline-first inventory tracker with barcode scanning, SQLite storage and REST API sync.',
          'Diagnosed and repaired IT hardware; managed warranty and service tracking in the company ERP.',
        ],
      },
    ],
  },
];

export const EDUCATION = [
  {
    degree: 'B.Sc. in Computer Science & Engineering',
    school: 'Daffodil International University',
    period: '2020 – 2024',
    result: 'CGPA 3.91 / 4.00',
    note: 'Thesis: PointNet for liver cancer detection on 3D point clouds.',
  },
  {
    degree: 'Higher Secondary Certificate (Science)',
    school: 'Notre Dame College, Dhaka',
    period: '2018',
    result: 'GPA 5.00 / 5.00',
  },
  {
    degree: 'Secondary School Certificate (Science)',
    school: 'Ansar VDP High School & College',
    period: '2016',
    result: 'GPA 5.00 / 5.00',
  },
];

export const TRAINING = [
  {
    name: 'Mastering DevOps (Batch 13)',
    org: 'Ostad',
    period: '2026',
    note: '18-module program: AWS, Terraform, Docker, Kubernetes, CI/CD, observability, DevSecOps and serverless. Every module ends in a documented, hands-on project; the capstone is a GitOps pipeline on Kubernetes.',
  },
  { name: 'Leadership Development Program', org: 'Bitopi Group', period: '' },
  { name: 'Gemba Walk & PDCA Training', org: 'Tarasima Apparels Ltd.', period: '' },
];

export const LANGUAGES = [
  { name: 'Bengali', level: 'Native' },
  { name: 'English', level: 'Professional (IELTS 6.5)' },
  { name: 'Hindi', level: 'Conversational' },
  { name: 'German', level: 'Elementary' },
];
