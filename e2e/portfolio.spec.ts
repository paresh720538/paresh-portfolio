import { expect, test, type Page } from '@playwright/test'

const BOOT_KEY = 'pt-boot-intro-seen'

async function skipBoot(page: Page) {
  await page.addInitScript((key) => {
    window.sessionStorage.setItem(key, '1')
  }, BOOT_KEY)
}

async function expectCarbonTheme(page: Page) {
  await expect(page.locator('.cds--g100')).toBeVisible()
  await expect(page.locator('.cds--header')).toBeVisible()
  await expect(page.locator('.cds--btn').first()).toBeVisible()

  const theme = await page.evaluate(() => {
    const root = getComputedStyle(document.documentElement)
    return {
      background: getComputedStyle(document.body).backgroundColor,
      cdsBackground: root.getPropertyValue('--cds-background').trim(),
      font: getComputedStyle(document.body).fontFamily,
    }
  })

  expect(theme.cdsBackground.toLowerCase()).toBe('#161616')
  expect(theme.background).toBe('rgb(22, 22, 22)')
  expect(theme.font.toLowerCase()).toContain('ibm plex sans')
}

test.beforeEach(async ({ page }) => {
  await skipBoot(page)
})

test('home keeps Carbon g100 and shows existing content', async ({ page }) => {
  await page.goto('/')
  await expectCarbonTheme(page)

  await expect(page.getByRole('heading', { name: 'Paresh Tripathy' })).toBeVisible()
  await expect(page.locator('.hero__role')).toHaveText('Senior Software Engineer · Python · FastAPI')
  await expect(page.locator('.metric-card .sr-only')).toHaveText(['~4 yrs', '40K', '3.6M', '40%'])
  await expect(page.locator('.metric-card__value').nth(0)).toContainText('~4 yrs')
  await expect(page.locator('.metric-card__value').nth(1)).toContainText('40K')
  await expect(page.locator('.metric-card__value').nth(2)).toContainText('3.6M')
  await expect(page.locator('.metric-card__value').nth(3)).toContainText('40%')
  await expect(page.getByRole('heading', { name: 'Featured case studies' })).toBeVisible()
  await expect(page.locator('.project-card')).toHaveCount(3)
  await expect(page.locator('.cds--skip-to-content')).toHaveAttribute('href', '#main-content')
  await expect(page).toHaveTitle(/Paresh Tripathy/)
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute(
    'href',
    'https://pareshtripathy.dev/',
  )
})

test('projects filter and case study stay on Carbon UI', async ({ page }) => {
  await page.goto('/projects')
  await expectCarbonTheme(page)
  await expect(page.getByRole('heading', { name: 'Projects' })).toBeVisible()
  await expect(page.locator('.project-card')).toHaveCount(5)

  await page.getByRole('button', { name: 'FastAPI' }).click()
  await expect(page).toHaveURL(/tag=FastAPI/)
  await expect(page.locator('.project-card')).toHaveCount(3)
  await expect(page.getByRole('heading', { name: 'Klosiq' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Healthcare Cell Analysis' })).toHaveCount(0)

  await page.getByRole('link', { name: 'View case study →' }).first().click()
  await expect(page).toHaveURL(/\/projects\/klosiq/)
  await expect(page.getByRole('heading', { name: 'Klosiq' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Architecture' })).toBeVisible()
  await expect(page.locator('.arch-svg')).toBeVisible()
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute(
    'href',
    'https://pareshtripathy.dev/projects/klosiq',
  )
})

test('experience and resume keep Carbon controls and real content', async ({ page }) => {
  await page.goto('/experience')
  await expectCarbonTheme(page)
  await expect(page.getByRole('heading', { name: 'Experience' })).toBeVisible()
  await expect(page.getByText('Nuage Biztech')).toBeVisible()
  await expect(page.getByText('SGPA 8.4')).toBeVisible()

  await page.goto('/resume')
  await expectCarbonTheme(page)
  await expect(page.getByRole('heading', { name: 'Resume' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Klosiq (Virtual Try-On Application)' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Retyre (Tyre Recycling Platform)' })).toBeVisible()
  await expect(page.getByText('Chetu India Pvt Ltd')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'CRS Application' })).toBeVisible()
  await expect(page.getByText('SGPA 8.4 / 10')).toBeVisible()
  await expect(page.getByText('https://linkedin.com/in/paresh-tripathy-9a3441256')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Download PDF' })).toHaveAttribute('href', '/resume.pdf')
  await expect(page.getByRole('link', { name: 'Download DOCX' })).toHaveAttribute(
    'href',
    '/Paresh_Tripathy_Resume.docx',
  )

  const pdf = await page.request.get('/resume.pdf')
  expect(pdf.ok()).toBeTruthy()
  expect(pdf.headers()['content-type']).toContain('application/pdf')

  const docx = await page.request.get('/Paresh_Tripathy_Resume.docx')
  expect(docx.ok()).toBeTruthy()
  expect((await docx.body()).byteLength).toBeGreaterThan(1000)
})

test('mobile navigation opens Carbon side nav', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'Carbon side nav is the mobile navigation')
  await page.goto('/')
  await expectCarbonTheme(page)
  await page.getByRole('button', { name: 'Open menu' }).click()
  await expect(page.getByRole('navigation', { name: 'Side navigation' })).toBeVisible()
  await page
    .getByRole('navigation', { name: 'Side navigation' })
    .getByRole('link', { name: 'Experience' })
    .click()
  await expect(page).toHaveURL(/\/experience/)
  await expect(page.getByRole('heading', { name: 'Experience' })).toBeVisible()
})

test('reduced motion skips the boot intro', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.addInitScript((key) => {
    window.sessionStorage.removeItem(key)
  }, BOOT_KEY)
  await page.goto('/')
  await expect(page.locator('.boot-intro')).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'Paresh Tripathy' })).toBeVisible()
})
