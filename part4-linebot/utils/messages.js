/**
 * WE SAVE — Orca Message Templates
 * All messages Orca (น้องออร์ก้า) sends to users via LINE
 */

const LIFF_URL = process.env.LIFF_URL || 'https://liff.line.me/your_liff_id';

// ── WELCOME ───────────────────────────────────────────────────
const welcome = () => ([
  {
    type: 'flex',
    altText: 'Welcome to WE SAVE — Orca Bot 🐋',
    contents: {
      type: 'bubble',
      size: 'mega',
      header: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#0B2340',
        paddingAll: '20px',
        contents: [
          {
            type: 'text',
            text: '🐋',
            size: '3xl',
            align: 'center',
          },
          {
            type: 'text',
            text: 'Hello! I\'m Orca',
            weight: 'bold',
            size: 'xl',
            color: '#00E5D4',
            align: 'center',
            margin: 'sm',
          },
          {
            type: 'text',
            text: 'WE SAVE — Your evacuation companion',
            size: 'sm',
            color: '#8FA3BF',
            align: 'center',
          },
        ],
      },
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '18px',
        contents: [
          {
            type: 'text',
            text: 'I\'m here to help you stay safe during floods. Let me get to know you first so I can find the safest route for your specific needs.',
            wrap: true,
            color: '#E8EDF5',
            size: 'sm',
            margin: 'none',
          },
          {
            type: 'button',
            style: 'primary',
            color: '#00B4A6',
            margin: 'xl',
            action: {
              type: 'uri',
              label: '✅ Register My Profile',
              uri: `${LIFF_URL}/onboarding`,
            },
          },
          {
            type: 'text',
            text: 'Takes about 1 minute. Your information is kept private.',
            size: 'xs',
            color: '#566880',
            align: 'center',
            margin: 'sm',
          },
        ],
      },
    },
  }
]);

// ── ONBOARDING STEP MESSAGES ──────────────────────────────────
const askMobility = () => ([
  {
    type: 'flex',
    altText: 'Orca: How do you get around?',
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '16px',
        contents: [
          { type: 'text', text: '🐋 Step 2 of 4', size: 'xs', color: '#566880' },
          {
            type: 'text',
            text: 'How do you usually get around?',
            weight: 'bold',
            color: '#E8EDF5',
            size: 'md',
            margin: 'sm',
            wrap: true,
          },
        ],
      },
      footer: {
        type: 'box',
        layout: 'vertical',
        spacing: 'sm',
        backgroundColor: '#112240',
        paddingAll: '12px',
        contents: [
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '🚶 Walking on my own', data: 'mobility=walking' },
          },
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '🦯 I use a walking cane', data: 'mobility=cane' },
          },
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '♿ I use a manual wheelchair', data: 'mobility=wheelchair_manual' },
          },
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '🦽 I use an electric wheelchair', data: 'mobility=wheelchair_electric' },
          },
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '🛏️ I need assistance (bedridden)', data: 'mobility=bedridden' },
          },
        ],
      },
    },
  }
]);

const askLivingAlone = () => ([
  {
    type: 'flex',
    altText: 'Orca: Do you live alone?',
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '16px',
        contents: [
          { type: 'text', text: '🐋 Step 3 of 4', size: 'xs', color: '#566880' },
          {
            type: 'text',
            text: 'Is anyone at home with you?',
            weight: 'bold',
            color: '#E8EDF5',
            size: 'md',
            margin: 'sm',
            wrap: true,
          },
          {
            type: 'text',
            text: 'This helps us prioritize who to reach first.',
            size: 'xs',
            color: '#566880',
            margin: 'sm',
            wrap: true,
          },
        ],
      },
      footer: {
        type: 'box',
        layout: 'vertical',
        spacing: 'sm',
        backgroundColor: '#112240',
        paddingAll: '12px',
        contents: [
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '🏠 I live alone', data: 'living=alone' },
          },
          {
            type: 'button', style: 'secondary',
            action: { type: 'postback', label: '👨‍👩‍👧 Family is with me', data: 'living=family' },
          },
        ],
      },
    },
  }
]);

const registrationComplete = (name) => ([
  {
    type: 'flex',
    altText: `Orca: Registration complete! 🎉`,
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '20px',
        contents: [
          { type: 'text', text: '🎉', size: '3xl', align: 'center' },
          {
            type: 'text',
            text: 'You\'re all set!',
            weight: 'bold',
            size: 'xl',
            color: '#00E5D4',
            align: 'center',
            margin: 'sm',
          },
          {
            type: 'text',
            text: `Thank you${name ? ', ' + name : ''}! Your profile is saved. I\'ll check in with you every week, and I\'ll send you a safe evacuation route if flooding is predicted in your area.`,
            size: 'sm',
            color: '#E8EDF5',
            wrap: true,
            margin: 'lg',
          },
          {
            type: 'text',
            text: '🐋 You can also type "route" anytime to see your current safe path.',
            size: 'xs',
            color: '#566880',
            wrap: true,
            margin: 'md',
          },
        ],
      },
    },
  }
]);

// ── WEEKLY CHECK-IN ───────────────────────────────────────────
const weeklyCheckin = (name) => ([
  {
    type: 'flex',
    altText: `Orca weekly check-in 🐋`,
    contents: {
      type: 'bubble',
      size: 'kilo',
      header: {
        type: 'box',
        layout: 'horizontal',
        backgroundColor: '#0B2340',
        paddingAll: '14px',
        contents: [
          { type: 'text', text: '🐋', size: 'xl' },
          {
            type: 'box',
            layout: 'vertical',
            margin: 'md',
            contents: [
              { type: 'text', text: `Hi${name ? ' ' + name.split(' ')[0] : ''}!`, weight: 'bold', color: '#E8EDF5', size: 'md' },
              { type: 'text', text: 'Weekly check-in from Orca', color: '#8FA3BF', size: 'xs' },
            ],
          },
        ],
      },
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '14px',
        spacing: 'md',
        contents: [
          {
            type: 'text',
            text: 'Q1 — How is your health this week?',
            weight: 'bold',
            color: '#E8EDF5',
            size: 'sm',
          },
          {
            type: 'box',
            layout: 'horizontal',
            spacing: 'sm',
            contents: [
              { type: 'button', flex: 1, style: 'primary', color: '#27AE60', height: 'sm',
                action: { type: 'postback', label: '😊 Great', data: 'checkin_q1=great' } },
              { type: 'button', flex: 1, style: 'secondary', height: 'sm',
                action: { type: 'postback', label: '🙂 OK', data: 'checkin_q1=ok' } },
              { type: 'button', flex: 1, style: 'primary', color: '#E83A3A', height: 'sm',
                action: { type: 'postback', label: '😔 Not well', data: 'checkin_q1=unwell' } },
            ],
          },
        ],
      },
    },
  }
]);

const checkinQ2 = () => ([
  {
    type: 'flex',
    altText: 'Orca: Any concerning symptoms?',
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '16px',
        spacing: 'md',
        contents: [
          { type: 'text', text: '🐋 Q2 of 3', size: 'xs', color: '#566880' },
          {
            type: 'text',
            text: 'Any concerning symptoms this week?',
            weight: 'bold',
            color: '#E8EDF5',
            size: 'sm',
            wrap: true,
          },
          {
            type: 'box',
            layout: 'horizontal',
            spacing: 'sm',
            contents: [
              { type: 'button', flex: 1, style: 'primary', color: '#27AE60', height: 'sm',
                action: { type: 'postback', label: '✓ None at all', data: 'checkin_q2=none' } },
              { type: 'button', flex: 1, style: 'primary', color: '#F5A623', height: 'sm',
                action: { type: 'postback', label: '⚠️ Yes, some', data: 'checkin_q2=some' } },
            ],
          },
        ],
      },
    },
  }
]);

const checkinQ3 = () => ([
  {
    type: 'flex',
    altText: 'Orca: Mobility this week?',
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '16px',
        spacing: 'md',
        contents: [
          { type: 'text', text: '🐋 Q3 of 3', size: 'xs', color: '#566880' },
          {
            type: 'text',
            text: 'How was getting around this week?',
            weight: 'bold',
            color: '#E8EDF5',
            size: 'sm',
            wrap: true,
          },
          {
            type: 'box',
            layout: 'vertical',
            spacing: 'sm',
            contents: [
              { type: 'button', style: 'secondary', height: 'sm',
                action: { type: 'postback', label: '👍 Same as usual', data: 'checkin_q3=normal' } },
              { type: 'button', style: 'secondary', height: 'sm',
                action: { type: 'postback', label: '↘️ A little harder', data: 'checkin_q3=worse' } },
              { type: 'button', style: 'primary', color: '#E83A3A', height: 'sm',
                action: { type: 'postback', label: '🆘 Much harder — need help', data: 'checkin_q3=much_worse' } },
            ],
          },
        ],
      },
    },
  }
]);

const checkinComplete = () => ([
  {
    type: 'text',
    text: '🐋 Got it — thank you! See you next week. Stay safe. 🌊',
  }
]);

// ── FLOOD ALERT ───────────────────────────────────────────────
const floodAlert = (userName, leadTimeHours, routeSteps, shelterName, isWheelchair) => ([
  {
    type: 'flex',
    altText: `⚠️ FLOOD ALERT — WE SAVE`,
    contents: {
      type: 'bubble',
      size: 'mega',
      header: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#8B0000',
        paddingAll: '16px',
        contents: [
          {
            type: 'box',
            layout: 'horizontal',
            contents: [
              { type: 'text', text: '⚠️', size: 'xl' },
              {
                type: 'box',
                layout: 'vertical',
                margin: 'md',
                contents: [
                  { type: 'text', text: 'FLOOD ALERT', weight: 'bold', color: '#FFFFFF', size: 'lg' },
                  { type: 'text', text: 'WE SAVE Emergency', color: '#FFAAAA', size: 'xs' },
                ],
              },
            ],
          },
        ],
      },
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '16px',
        spacing: 'md',
        contents: [
          {
            type: 'text',
            text: `${userName ? userName.split(' ')[0] + ', f' : 'F'}looding is predicted to reach your area in ${leadTimeHours} hours.`,
            wrap: true,
            color: '#E8EDF5',
            size: 'sm',
            weight: 'bold',
          },
          {
            type: 'separator',
          },
          {
            type: 'text',
            text: `🗺️ YOUR SAFE ROUTE${isWheelchair ? ' (wheelchair-compatible)' : ''}`,
            size: 'xs',
            color: '#00E5D4',
            weight: 'bold',
          },
          ...routeSteps.map((step, i) => ({
            type: 'text',
            text: step,
            size: 'sm',
            color: step.includes('⚠️') ? '#F5A623' : '#E8EDF5',
            wrap: true,
            margin: 'sm',
          })),
          {
            type: 'text',
            text: `🏠 Destination: ${shelterName}`,
            size: 'sm',
            color: '#00E5D4',
            weight: 'bold',
            margin: 'md',
            wrap: true,
          },
          {
            type: 'text',
            text: '📴 This route works without internet — save this message now.',
            size: 'xs',
            color: '#F5A623',
            wrap: true,
            margin: 'sm',
          },
        ],
      },
      footer: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#0B1628',
        paddingAll: '12px',
        spacing: 'sm',
        contents: [
          {
            type: 'button',
            style: 'primary',
            color: '#E83A3A',
            action: { type: 'postback', label: '🆘 SOS — I need help now', data: 'action=sos' },
          },
          {
            type: 'box',
            layout: 'horizontal',
            spacing: 'sm',
            contents: [
              {
                type: 'button',
                flex: 1,
                style: 'secondary',
                height: 'sm',
                action: { type: 'postback', label: '✓ I\'m leaving now', data: 'action=evacuating' },
              },
              {
                type: 'button',
                flex: 1,
                style: 'secondary',
                height: 'sm',
                action: { type: 'postback', label: '🗺️ Show full map', data: 'action=showmap' },
              },
            ],
          },
          {
            type: 'text',
            text: 'Emergency: 1784 · Civil Defense: 074-200-999',
            size: 'xs',
            color: '#566880',
            align: 'center',
          },
        ],
      },
    },
  }
]);

// ── SOS CONFIRMATION ──────────────────────────────────────────
const sosConfirmed = (userName, score) => ([
  {
    type: 'flex',
    altText: 'SOS received — help is coming',
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '20px',
        spacing: 'md',
        contents: [
          { type: 'text', text: '🆘', size: '3xl', align: 'center' },
          {
            type: 'text',
            text: 'SOS Received',
            weight: 'bold',
            size: 'xl',
            color: '#FF6B6B',
            align: 'center',
          },
          {
            type: 'text',
            text: 'Your location has been sent to the rescue team and local health volunteer (อสม.). Help is on the way.',
            size: 'sm',
            color: '#E8EDF5',
            wrap: true,
            align: 'center',
            margin: 'md',
          },
          {
            type: 'text',
            text: `Priority score: ${score}/100 — you are in the rescue queue.`,
            size: 'xs',
            color: '#F5A623',
            align: 'center',
            margin: 'sm',
          },
          {
            type: 'separator',
            margin: 'lg',
          },
          {
            type: 'text',
            text: 'While you wait:\n• Stay in the highest spot available\n• Signal with a flashlight or bright cloth\n• Keep this phone charged',
            size: 'xs',
            color: '#8FA3BF',
            wrap: true,
            margin: 'md',
          },
          {
            type: 'text',
            text: 'Emergency call: 1784',
            size: 'sm',
            color: '#FF6B6B',
            weight: 'bold',
            align: 'center',
            margin: 'lg',
          },
        ],
      },
    },
  }
]);

// ── SAFE ROUTE (on request) ───────────────────────────────────
const safeRoute = (user, routeData) => {
  const steps = routeData.step_by_step_thai || routeData.step_by_step || [];
  const summary = routeData.route_summary || {};
  return [
    {
      type: 'flex',
      altText: 'Your safe evacuation route',
      contents: {
        type: 'bubble',
        size: 'mega',
        header: {
          type: 'box',
          layout: 'vertical',
          backgroundColor: '#0B2340',
          paddingAll: '14px',
          contents: [
            { type: 'text', text: '🗺️ Your Safe Route', weight: 'bold', color: '#00E5D4', size: 'md' },
            {
              type: 'text',
              text: `${routeData.mobility_type || 'personalized'} · ${summary.total_distance_m || 0}m · ~${summary.estimated_time_min || 0} min`,
              size: 'xs',
              color: '#8FA3BF',
            },
          ],
        },
        body: {
          type: 'box',
          layout: 'vertical',
          backgroundColor: '#112240',
          paddingAll: '14px',
          spacing: 'sm',
          contents: steps.slice(0, 6).map((step, i) => ({
            type: 'text',
            text: step,
            size: 'sm',
            color: step.includes('⚠️') ? '#F5A623' : '#E8EDF5',
            wrap: true,
          })),
        },
        footer: {
          type: 'box',
          layout: 'vertical',
          backgroundColor: '#0B1628',
          paddingAll: '10px',
          contents: [
            {
              type: 'text',
              text: '📴 Save this message — works offline',
              size: 'xs',
              color: '#566880',
              align: 'center',
            },
          ],
        },
      },
    }
  ];
};

// ── HELP MENU ─────────────────────────────────────────────────
const helpMenu = () => ([
  {
    type: 'flex',
    altText: 'Orca — What can I help with?',
    contents: {
      type: 'bubble',
      size: 'kilo',
      body: {
        type: 'box',
        layout: 'vertical',
        backgroundColor: '#112240',
        paddingAll: '16px',
        spacing: 'md',
        contents: [
          { type: 'text', text: '🐋 What can I help with?', weight: 'bold', color: '#E8EDF5', size: 'md' },
          { type: 'separator', margin: 'md' },
          {
            type: 'box',
            layout: 'vertical',
            spacing: 'sm',
            margin: 'md',
            contents: [
              { type: 'button', style: 'secondary', height: 'sm',
                action: { type: 'postback', label: '🗺️ Show my safe route', data: 'action=route' } },
              { type: 'button', style: 'secondary', height: 'sm',
                action: { type: 'postback', label: '📋 Update my profile', data: 'action=update' } },
              { type: 'button', style: 'secondary', height: 'sm',
                action: { type: 'postback', label: '🏠 Find nearest shelter', data: 'action=shelter' } },
              { type: 'button', style: 'primary', color: '#E83A3A', height: 'sm',
                action: { type: 'postback', label: '🆘 SOS Emergency', data: 'action=sos' } },
            ],
          },
        ],
      },
    },
  }
]);

module.exports = {
  welcome,
  askMobility,
  askLivingAlone,
  registrationComplete,
  weeklyCheckin,
  checkinQ2,
  checkinQ3,
  checkinComplete,
  floodAlert,
  sosConfirmed,
  safeRoute,
  helpMenu,
};
