import { Button, Column, Grid } from '@carbon/react'
import { Seo } from '../components/Seo'
import { useContent } from '../hooks/useContent'
import { Reveal } from '../motion/Motion'

export function ResumePage() {
  const { profile, resume } = useContent()
  const pdfHref = profile.resumeUrl || '/resume.pdf'
  const docxHref = profile.resumeDocxUrl || '/Paresh_Tripathy_Resume.docx'

  return (
    <>
      <Seo
        title="Resume"
        description="View or download Paresh Tripathy’s senior software engineer resume."
        path="/resume"
      />
      <Grid narrow>
        <Column lg={16} md={8} sm={4}>
          <Reveal>
            <header className="page-header">
              <h1 className="hero__title">
                <span className="hero__name">Resume</span>
              </h1>
              <p className="section__lede">
                Senior backend resume for {profile.name}. Download the ATS PDF for most portals, or
                the DOCX if a form asks for Word.
              </p>
              <div className="hero__actions">
                <Button as="a" href={pdfHref} download="Paresh_Tripathy_Resume.pdf">
                  Download PDF
                </Button>
                <Button
                  kind="secondary"
                  as="a"
                  href={docxHref}
                  download="Paresh_Tripathy_Resume.docx"
                >
                  Download DOCX
                </Button>
                <Button kind="tertiary" as="a" href={pdfHref} target="_blank" rel="noreferrer">
                  Open PDF
                </Button>
              </div>
            </header>
          </Reveal>

          <article className="resume-doc" aria-label={`${resume.name} resume`}>
            <header className="resume-doc__header">
              <h2 className="resume-doc__name">{resume.name}</h2>
              <p className="resume-doc__title">{resume.title}</p>
              <p className="resume-doc__contact">{resume.contact}</p>
              <p className="resume-doc__contact">{resume.links}</p>
            </header>

            <section className="resume-doc__section" aria-labelledby="resume-summary">
              <h3 id="resume-summary" className="resume-doc__heading">
                Summary
              </h3>
              <p className="resume-doc__body">{resume.summary}</p>
            </section>

            <section className="resume-doc__section" aria-labelledby="resume-skills">
              <h3 id="resume-skills" className="resume-doc__heading">
                Skills
              </h3>
              <dl className="resume-doc__skills">
                {resume.skills.map((row) => (
                  <div key={row.label} className="resume-doc__skill">
                    <dt>{row.label}</dt>
                    <dd>{row.value}</dd>
                  </div>
                ))}
              </dl>
            </section>

            <section className="resume-doc__section" aria-labelledby="resume-experience">
              <h3 id="resume-experience" className="resume-doc__heading">
                Experience
              </h3>
              {resume.experience.map((role) => (
                <div key={`${role.company}-${role.dates}`} className="resume-doc__role">
                  <div className="resume-doc__role-head">
                    <p className="resume-doc__role-title">
                      {role.title} | {role.company} | {role.location}
                    </p>
                    <p className="resume-doc__dates">{role.dates}</p>
                  </div>
                  {role.intro ? <p className="resume-doc__intro">{role.intro}</p> : null}
                  {role.projects.map((project) => (
                    <div key={project.name} className="resume-doc__project">
                      <h4 className="resume-doc__project-name">{project.name}</h4>
                      <ul className="resume-doc__bullets">
                        {project.bullets.map((bullet) => (
                          <li key={bullet}>{bullet}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              ))}
            </section>

            <section className="resume-doc__section" aria-labelledby="resume-education">
              <h3 id="resume-education" className="resume-doc__heading">
                Education
              </h3>
              <div className="resume-doc__role-head">
                <p className="resume-doc__role-title">{resume.education.degree}</p>
                <p className="resume-doc__dates">{resume.education.dates}</p>
              </div>
              <p className="resume-doc__body">
                {resume.education.school} | {resume.education.detail}
              </p>
            </section>
          </article>

          <div className="resume-preview">
            <h2 className="section__title section__title--rule">PDF preview</h2>
            <iframe
              className="resume-frame"
              title={`${profile.name} resume PDF`}
              src={`${pdfHref}#view=FitH`}
            />
            <p className="arch-diagram__note resume-preview__hint">
              If the preview is blank, use Download PDF or Open PDF. Some browsers block inline PDF
              embedding.
            </p>
          </div>
        </Column>
      </Grid>
    </>
  )
}
