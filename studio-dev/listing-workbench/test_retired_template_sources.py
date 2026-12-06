import copy,unittest
from PIL import Image
from test_image_workflow_sources import SourceBoundary
from image_workflow_sources import list_sources
import image_engine as engine

class RetirementBoundary(SourceBoundary):
 def test_completed_revision_hides_only_actual_superseded_bytes_without_deleting_history(self):
  first=self.task();alias=self.task();new=self.task();new['results'][0]['image']=engine.cache(Image.new('RGB',(80,80),'blue'))['url']
  new['request']['detailTemplateRevision']={'baseTaskId':first['id'],'leaves':{'0':{'taskId':'leaf'}},'colourFeasibilityEvidence':{'sourceSha256':engine.asset(self.image)[1]}}
  engine.save(new);before=copy.deepcopy(first)
  self.assertEqual([i['taskId']for i in list_sources('p')],[new['id']])
  self.assertEqual(engine.get(first['id']),before);self.assertEqual(engine.get(alias['id'])['status'],'completed')
 def test_unfinished_revision_never_retires_existing_source(self):
  first=self.task();new=self.task(status='needs_revision')
  new['request']['detailTemplateRevision']={'baseTaskId':first['id'],'leaves':{'0':{}},'colourFeasibilityEvidence':{'sourceSha256':engine.asset(self.image)[1]}}
  engine.save(new);self.assertEqual([i['taskId']for i in list_sources('p')],[first['id']])

if __name__=='__main__':unittest.main()
